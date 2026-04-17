#!/usr/bin/env python3
"""
Kafka consumer: loads data into MongoDB as embedded documents.
Follows DELab7 pattern — batch collection, then insert.
"""

import os
import sys
import json
from time import sleep
from datetime import datetime
from kafka import KafkaConsumer, KafkaProducer
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

BATCH_SIZE = 500


def load_reference_collections(db):
    """Load dimension reference collections for frontend dropdowns."""
    import csv

    # Products
    product_path = os.path.join(config.DATA_CLEANED_DIR, 'dim_product.csv')
    if os.path.exists(product_path):
        products = []
        with open(product_path, 'r') as f:
            for row in csv.DictReader(f):
                products.append({
                    'product_key': int(row['product_key']),
                    'stock_code': row['stock_code'],
                    'description': row['description'],
                    'category': row['category']
                })
        if products:
            db.products.delete_many({})
            db.products.insert_many(products)
            print(f"  products: {len(products)} documents")

    # Customers
    customer_path = os.path.join(config.DATA_CLEANED_DIR, 'dim_customer.csv')
    if os.path.exists(customer_path):
        customers = []
        with open(customer_path, 'r') as f:
            for row in csv.DictReader(f):
                customers.append({
                    'customer_key': int(row['customer_key']),
                    'customer_id': row['customer_id'],
                    'country': row['country'],
                    'region': row['region']
                })
        if customers:
            db.customers.delete_many({})
            db.customers.insert_many(customers)
            print(f"  customers: {len(customers)} documents")


def build_embedded_document(row, product_lookup, customer_lookup):
    """Build a denormalized MongoDB document from a sales record."""
    stock_code = str(row.get('stock_code', '')).strip().upper()
    customer_id = str(row.get('customer_id', '')).strip()

    product = product_lookup.get(stock_code, {})
    customer = customer_lookup.get(customer_id, {})

    # Parse date info
    date_key = int(row['date_key'])
    try:
        dt = datetime.strptime(str(date_key), '%Y%m%d')
        date_info = {
            'full_date': dt.strftime('%Y-%m-%d'),
            'day_of_week': dt.strftime('%A'),
            'day_of_month': dt.day,
            'month': dt.month,
            'month_name': dt.strftime('%B'),
            'quarter': (dt.month - 1) // 3 + 1,
            'year': dt.year,
            'is_weekend': dt.weekday() >= 5,
            'date_key': date_key
        }
    except ValueError:
        date_info = {'date_key': date_key}

    return {
        'order_id': str(row['invoice_no']),
        'date': date_info,
        'customer': {
            'customer_id': customer_id,
            'country': customer.get('country', 'Unknown'),
            'region': customer.get('region', 'Unknown')
        },
        'product': {
            'stock_code': stock_code,
            'description': product.get('description', 'Unknown'),
            'category': product.get('category', 'Other')
        },
        'quantity': int(row['quantity']),
        'unit_price': float(row['unit_price']),
        'total_amount': float(row['total_amount'])
    }


def consume_sales(db):
    """Consume sales data from Kafka and load into MongoDB."""
    import csv

    # Build lookup dictionaries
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
        group_id='mongo-consumer-group'
    )

    print("\nWaiting for sales data from Kafka...")
    batch = []
    total = 0

    for message in consumer:
        try:
            row = json.loads(message.value.decode())
        except json.JSONDecodeError:
            continue

        doc = build_embedded_document(row, product_lookup, customer_lookup)
        batch.append(doc)

        if len(batch) >= BATCH_SIZE:
            db.sales.insert_many(batch)
            total += len(batch)
            batch = []
            if total % 5000 == 0:
                print(f"  Inserted {total} documents...")

    # Insert remaining
    if batch:
        db.sales.insert_many(batch)
        total += len(batch)

    count = db.sales.count_documents({})
    print(f"\nMongoDB loading complete: {total} new documents inserted")
    print(f"  Total sales documents: {count}")

    consumer.close()


if __name__ == '__main__':
    print("=" * 50)
    print("MongoDB Kafka Consumer")
    print("=" * 50)

    client = MongoClient(
        host=config.MONGO_HOST,
        port=config.MONGO_PORT,
        username=config.MONGO_USER,
        password=config.MONGO_PASSWORD,
        authSource='admin'
    )
    db = client[config.MONGO_DATABASE]
    print("Connected to MongoDB")

    # Load reference collections
    print("\nLoading reference collections...")
    load_reference_collections(db)

    # Consume and load sales
    consume_sales(db)

    # Send completion trigger
    producer = KafkaProducer(
        bootstrap_servers=config.KAFKA_BOOTSTRAP_SERVERS,
        api_version=(2, 0, 2)
    )
    producer.send('db-load-complete', b'mongo load complete')
    producer.flush()
    producer.close()
    print("\nMONGO LOAD COMPLETE EVENT SENT")

    client.close()
