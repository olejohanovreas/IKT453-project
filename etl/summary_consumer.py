#!/usr/bin/env python3
"""
Summary consumer: loads pre-aggregated summaries into all three databases.
Consumes from 'summary-data' Kafka topic.
"""

import os
import sys
import json
from kafka import KafkaConsumer
import mysql.connector
from pymongo import MongoClient
from cassandra.cluster import Cluster
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config


def load_mysql_summaries(summaries):
    """Load summaries into MySQL summary tables."""
    conn = mysql.connector.connect(
        host=config.MYSQL_HOST,
        port=config.MYSQL_PORT,
        database=config.MYSQL_DATABASE,
        user=config.MYSQL_USER,
        password=config.MYSQL_PASSWORD
    )
    cursor = conn.cursor()

    for item in summaries.get('monthly_category', []):
        cursor.execute(
            """REPLACE INTO summary_monthly_category
               (year, month, category, total_revenue, total_quantity, order_count, avg_order_value)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (item['year'], item['month'], item['category'],
             item['total_revenue'], item['total_quantity'],
             item['order_count'], item['avg_order_value'])
        )

    for item in summaries.get('quarterly_country', []):
        cursor.execute(
            """REPLACE INTO summary_quarterly_country
               (year, quarter, country, total_revenue, total_quantity, customer_count)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (item['year'], item['quarter'], item['country'],
             item['total_revenue'], item['total_quantity'],
             item['customer_count'])
        )

    for item in summaries.get('daily_sales', []):
        cursor.execute(
            """REPLACE INTO summary_daily_sales
               (date_key, total_revenue, total_orders, total_quantity)
               VALUES (%s, %s, %s, %s)""",
            (item['date_key'], item['total_revenue'],
             item['total_orders'], item['total_quantity'])
        )

    conn.commit()
    cursor.close()
    conn.close()
    print("  MySQL summary tables loaded")


def load_mongo_summaries(summaries):
    """Load summaries into MongoDB summary collections."""
    client = MongoClient(
        host=config.MONGO_HOST,
        port=config.MONGO_PORT,
        username=config.MONGO_USER,
        password=config.MONGO_PASSWORD,
        authSource='admin'
    )
    db = client[config.MONGO_DATABASE]

    if summaries.get('monthly_category'):
        db.summary_monthly_category.delete_many({})
        db.summary_monthly_category.insert_many(summaries['monthly_category'])

    if summaries.get('quarterly_country'):
        db.summary_quarterly_country.delete_many({})
        db.summary_quarterly_country.insert_many(summaries['quarterly_country'])

    if summaries.get('daily_sales'):
        db.summary_daily_sales.delete_many({})
        db.summary_daily_sales.insert_many(summaries['daily_sales'])

    client.close()
    print("  MongoDB summary collections loaded")


def load_cassandra_summaries(summaries):
    """Load summaries into Cassandra summary tables."""
    cluster = Cluster([config.CASSANDRA_HOST], port=config.CASSANDRA_PORT)
    session = cluster.connect(config.CASSANDRA_KEYSPACE)

    stmt_monthly = session.prepare(
        """INSERT INTO summary_monthly_category
           (year, month, category, total_revenue, total_quantity, order_count)
           VALUES (?, ?, ?, ?, ?, ?)"""
    )

    stmt_quarterly = session.prepare(
        """INSERT INTO summary_quarterly_country
           (year, quarter, country, total_revenue, total_quantity, customer_count)
           VALUES (?, ?, ?, ?, ?, ?)"""
    )

    stmt_daily = session.prepare(
        """INSERT INTO summary_daily_sales
           (date_key, total_revenue, total_orders, total_quantity)
           VALUES (?, ?, ?, ?)"""
    )

    for item in summaries.get('monthly_category', []):
        session.execute(stmt_monthly, (
            int(item['year']), int(item['month']), item['category'],
            Decimal(str(item['total_revenue'])), int(item['total_quantity']),
            int(item['order_count'])
        ))

    for item in summaries.get('quarterly_country', []):
        session.execute(stmt_quarterly, (
            int(item['year']), int(item['quarter']), item['country'],
            Decimal(str(item['total_revenue'])), int(item['total_quantity']),
            int(item['customer_count'])
        ))

    for item in summaries.get('daily_sales', []):
        session.execute(stmt_daily, (
            int(item['date_key']),
            Decimal(str(item['total_revenue'])), int(item['total_orders']),
            int(item['total_quantity'])
        ))

    session.shutdown()
    cluster.shutdown()
    print("  Cassandra summary tables loaded")


if __name__ == '__main__':
    print("=" * 50)
    print("Summary Consumer")
    print("=" * 50)

    consumer = KafkaConsumer(
        'summary-data',
        bootstrap_servers=config.KAFKA_BOOTSTRAP_SERVERS,
        api_version=(2, 0, 2),
        auto_offset_reset='earliest',
        consumer_timeout_ms=10000,
        group_id='summary-consumer-group'
    )

    # Collect all summary records by type
    summaries = {
        'monthly_category': [],
        'quarterly_country': [],
        'daily_sales': []
    }

    print("\nConsuming summary data from Kafka...")
    total = 0
    for message in consumer:
        try:
            msg = json.loads(message.value.decode())
            summary_type = msg['type']
            if summary_type in summaries:
                summaries[summary_type].append(msg['data'])
                total += 1
        except (json.JSONDecodeError, KeyError):
            continue

    consumer.close()

    print(f"  Received {total} summary records")
    for k, v in summaries.items():
        print(f"    {k}: {len(v)} rows")

    # Load into all three databases
    print("\nLoading summaries into databases...")
    load_mysql_summaries(summaries)
    load_mongo_summaries(summaries)
    load_cassandra_summaries(summaries)

    print("\nAll summary tables populated!")
