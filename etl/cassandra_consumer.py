#!/usr/bin/env python3
"""
Kafka consumer: loads data into Cassandra query-driven tables.
Each sales record is written to multiple tables (denormalized by query pattern).
Follows DELab7 pattern — batch collection, then INSERT.
"""

import os
import sys
import json
from time import sleep
from datetime import datetime
from kafka import KafkaConsumer, KafkaProducer
from cassandra.cluster import Cluster
from cassandra.query import BatchStatement, SimpleStatement

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

BATCH_SIZE = 50  # Cassandra batches should be smaller


def prepare_statements(session):
    """Prepare INSERT statements for all query-driven tables."""
    stmts = {}

    stmts['by_date_category'] = session.prepare(
        """INSERT INTO sales_by_date_category
           (year, month, category, order_id, stock_code, description,
            customer_id, country, quantity, unit_price, total_amount)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"""
    )

    stmts['by_country'] = session.prepare(
        """INSERT INTO sales_by_country
           (country, year, quarter, order_id, stock_code, category,
            quantity, total_amount, customer_id)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"""
    )

    stmts['by_product'] = session.prepare(
        """INSERT INTO sales_by_product
           (category, stock_code, description, year, order_id,
            quantity, total_amount, customer_id, country)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"""
    )

    return stmts


def parse_date_fields(date_key_str):
    """Extract year, month, quarter from date_key."""
    try:
        dt = datetime.strptime(str(int(float(date_key_str))), '%Y%m%d')
        return dt.year, dt.month, (dt.month - 1) // 3 + 1
    except (ValueError, TypeError):
        return None, None, None


def consume_sales(session, stmts):
    """Consume sales data from Kafka and load into all Cassandra tables."""
    import csv

    # Build lookups from cleaned dimension files
    product_lookup = {}
    product_path = os.path.join(config.DATA_CLEANED_DIR, 'dim_product.csv')
    if os.path.exists(product_path):
        with open(product_path, 'r') as f:
            for row in csv.DictReader(f):
                product_lookup[row['stock_code']] = row

    customer_lookup = {}
    customer_path = os.path.join(config.DATA_CLEANED_DIR, 'dim_customer.csv')
    if os.path.exists(customer_path):
        with open(customer_path, 'r') as f:
            for row in csv.DictReader(f):
                customer_lookup[row['customer_id']] = row

    consumer = KafkaConsumer(
        'sales-data',
        bootstrap_servers=config.KAFKA_BOOTSTRAP_SERVERS,
        api_version=(2, 0, 2),
        auto_offset_reset='earliest',
        consumer_timeout_ms=10000,
        group_id='cassandra-consumer-group'
    )

    print("\nWaiting for sales data from Kafka...")
    total = 0
    skipped = 0

    for message in consumer:
        try:
            row = json.loads(message.value.decode())
        except json.JSONDecodeError:
            continue

        stock_code = str(row.get('stock_code', '')).strip().upper()
        customer_id = str(row.get('customer_id', '')).strip()
        order_id = str(row.get('invoice_no', ''))

        product = product_lookup.get(stock_code, {})
        customer = customer_lookup.get(customer_id, {})

        year, month, quarter = parse_date_fields(row.get('date_key', ''))
        if year is None:
            skipped += 1
            continue

        category = product.get('category', 'Other')
        description = product.get('description', 'Unknown')
        country = customer.get('country', 'Unknown')
        quantity = int(row.get('quantity', 0))
        unit_price = float(row.get('unit_price', 0))
        total_amount = float(row.get('total_amount', 0))

        from decimal import Decimal
        unit_price_d = Decimal(str(unit_price))
        total_amount_d = Decimal(str(total_amount))

        try:
            # Insert into all query-driven tables
            session.execute(stmts['by_date_category'], (
                year, month, category, order_id, stock_code, description,
                customer_id, country, quantity, unit_price_d, total_amount_d
            ))

            session.execute(stmts['by_country'], (
                country, year, quarter, order_id, stock_code, category,
                quantity, total_amount_d, customer_id
            ))

            session.execute(stmts['by_product'], (
                category, stock_code, description, year, order_id,
                quantity, total_amount_d, customer_id, country
            ))

            total += 1
            if total % 5000 == 0:
                print(f"  Inserted {total} records (across all tables)...")

        except Exception as e:
            skipped += 1
            if skipped <= 5:
                print(f"  Warning: {e}")

    print(f"\nCassandra loading complete: {total} records inserted, {skipped} skipped")

    # Verify counts
    for table in ['sales_by_date_category', 'sales_by_country', 'sales_by_product']:
        rows = session.execute(f"SELECT COUNT(*) FROM {table}")
        count = rows.one()[0]
        print(f"  {table}: {count} rows")

    consumer.close()


if __name__ == '__main__':
    print("=" * 50)
    print("Cassandra Kafka Consumer")
    print("=" * 50)

    cluster = Cluster([config.CASSANDRA_HOST], port=config.CASSANDRA_PORT)
    session = cluster.connect(config.CASSANDRA_KEYSPACE)
    print("Connected to Cassandra")

    stmts = prepare_statements(session)
    consume_sales(session, stmts)

    # Send completion trigger
    producer = KafkaProducer(
        bootstrap_servers=config.KAFKA_BOOTSTRAP_SERVERS,
        api_version=(2, 0, 2)
    )
    producer.send('db-load-complete', b'cassandra load complete')
    producer.flush()
    producer.close()
    print("\nCASSANDRA LOAD COMPLETE EVENT SENT")

    session.shutdown()
    cluster.shutdown()
