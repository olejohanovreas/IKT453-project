#!/usr/bin/env python3
"""
Kafka consumer: loads data into MySQL star schema.
Follows DELab7 pattern — batch collection, then INSERT.
"""

import os
import sys
import json
from time import sleep
import mysql.connector
from mysql.connector import Error
from kafka import KafkaConsumer, KafkaProducer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

BATCH_SIZE = 500


def load_dimensions(conn):
    """Load dimension CSVs directly into MySQL (faster than via Kafka)."""
    import csv
    cursor = conn.cursor()

    # Load dim_date
    dim_date_path = os.path.join(config.DATA_CLEANED_DIR, 'dim_date.csv')
    with open(dim_date_path, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            cursor.execute(
                """INSERT IGNORE INTO dim_date
                   (date_key, full_date, day_of_week, day_of_month, month, month_name, quarter, year, is_weekend)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (row['date_key'], row['full_date'], row['day_of_week'],
                 row['day_of_month'], row['month'], row['month_name'],
                 row['quarter'], row['year'], row['is_weekend'] == 'True')
            )
    conn.commit()
    cursor.execute("SELECT COUNT(*) FROM dim_date")
    print(f"  dim_date: {cursor.fetchone()[0]} rows")

    # Load dim_product
    dim_product_path = os.path.join(config.DATA_CLEANED_DIR, 'dim_product.csv')
    with open(dim_product_path, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            cursor.execute(
                """INSERT IGNORE INTO dim_product (product_key, stock_code, description, category)
                   VALUES (%s, %s, %s, %s)""",
                (row['product_key'], row['stock_code'],
                 row['description'][:255] if row['description'] else None,
                 row['category'])
            )
    conn.commit()
    cursor.execute("SELECT COUNT(*) FROM dim_product")
    print(f"  dim_product: {cursor.fetchone()[0]} rows")

    # Load dim_customer
    dim_customer_path = os.path.join(config.DATA_CLEANED_DIR, 'dim_customer.csv')
    with open(dim_customer_path, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            cursor.execute(
                """INSERT IGNORE INTO dim_customer (customer_key, customer_id, country, region)
                   VALUES (%s, %s, %s, %s)""",
                (row['customer_key'], row['customer_id'], row['country'], row['region'])
            )
    conn.commit()
    cursor.execute("SELECT COUNT(*) FROM dim_customer")
    print(f"  dim_customer: {cursor.fetchone()[0]} rows")

    cursor.close()


def consume_sales(conn):
    """Consume sales data from Kafka and load into fact_sales."""
    cursor = conn.cursor()

    consumer = KafkaConsumer(
        'sales-data',
        bootstrap_servers=config.KAFKA_BOOTSTRAP_SERVERS,
        api_version=(2, 0, 2),
        auto_offset_reset='earliest',
        consumer_timeout_ms=10000,
        group_id='mysql-consumer-group'
    )

    query = """INSERT INTO fact_sales
               (order_id, product_key, customer_key, date_key, quantity, unit_price, total_amount)
               VALUES (%s, %s, %s, %s, %s, %s, %s)"""

    # Build dimension lookups
    cursor.execute("SELECT stock_code, product_key FROM dim_product")
    product_map = {row[0]: row[1] for row in cursor.fetchall()}

    cursor.execute("SELECT customer_id, customer_key FROM dim_customer")
    customer_map = {row[0]: row[1] for row in cursor.fetchall()}

    print("\nWaiting for sales data from Kafka...")
    batch = []
    total = 0
    skipped = 0

    for message in consumer:
        try:
            row = json.loads(message.value.decode())
        except json.JSONDecodeError:
            continue

        stock_code = str(row.get('stock_code', '')).strip().upper()
        customer_id = str(row.get('customer_id', '')).strip()
        product_key = product_map.get(stock_code)
        customer_key = customer_map.get(customer_id)

        if product_key is None or customer_key is None:
            skipped += 1
            continue

        batch.append((
            str(row['invoice_no']),
            product_key,
            customer_key,
            int(row['date_key']),
            int(row['quantity']),
            float(row['unit_price']),
            float(row['total_amount'])
        ))

        if len(batch) >= BATCH_SIZE:
            cursor.executemany(query, batch)
            conn.commit()
            total += len(batch)
            batch = []
            if total % 5000 == 0:
                print(f"  Inserted {total} rows...")

    # Insert remaining
    if batch:
        cursor.executemany(query, batch)
        conn.commit()
        total += len(batch)

    cursor.execute("SELECT COUNT(*) FROM fact_sales")
    count = cursor.fetchone()[0]

    print(f"\nMySQL loading complete: {total} new rows inserted, {skipped} skipped")
    print(f"  Total fact_sales rows: {count}")

    consumer.close()
    cursor.close()


if __name__ == '__main__':
    print("=" * 50)
    print("MySQL Kafka Consumer")
    print("=" * 50)

    try:
        conn = mysql.connector.connect(
            host=config.MYSQL_HOST,
            port=config.MYSQL_PORT,
            database=config.MYSQL_DATABASE,
            user=config.MYSQL_USER,
            password=config.MYSQL_PASSWORD
        )

        if conn.is_connected():
            print("Connected to MySQL")

        # Load dimensions first
        print("\nLoading dimensions...")
        load_dimensions(conn)

        # Consume and load facts
        consume_sales(conn)

        # Send completion trigger
        producer = KafkaProducer(
            bootstrap_servers=config.KAFKA_BOOTSTRAP_SERVERS,
            api_version=(2, 0, 2)
        )
        producer.send('db-load-complete', b'mysql load complete')
        producer.flush()
        producer.close()
        print("\nMYSQL LOAD COMPLETE EVENT SENT")

    except Error as e:
        print(f"MySQL Error: {e}")
    finally:
        if conn and conn.is_connected():
            conn.close()
