#!/usr/bin/env python3
"""
Summary producer: reads from databases, computes aggregations,
and publishes aggregated data to Kafka summary topic.
Triggered by db-load-complete event (DELab7 pattern).
"""

import os
import sys
import json
from kafka import KafkaConsumer, KafkaProducer
import mysql.connector
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config


def compute_mysql_summaries(conn):
    """Compute summary aggregations from MySQL fact tables."""
    cursor = conn.cursor(dictionary=True)
    summaries = {}

    # Monthly sales by category
    cursor.execute("""
        SELECT dd.year, dd.month, dp.category,
               SUM(fs.total_amount) AS total_revenue,
               SUM(fs.quantity) AS total_quantity,
               COUNT(DISTINCT fs.order_id) AS order_count,
               AVG(fs.total_amount) AS avg_order_value
        FROM fact_sales fs
        JOIN dim_date dd ON fs.date_key = dd.date_key
        JOIN dim_product dp ON fs.product_key = dp.product_key
        GROUP BY dd.year, dd.month, dp.category
    """)
    summaries['monthly_category'] = cursor.fetchall()

    # Quarterly sales by country
    cursor.execute("""
        SELECT dd.year, dd.quarter, dc.country,
               SUM(fs.total_amount) AS total_revenue,
               SUM(fs.quantity) AS total_quantity,
               COUNT(DISTINCT dc.customer_id) AS customer_count
        FROM fact_sales fs
        JOIN dim_date dd ON fs.date_key = dd.date_key
        JOIN dim_customer dc ON fs.customer_key = dc.customer_key
        GROUP BY dd.year, dd.quarter, dc.country
    """)
    summaries['quarterly_country'] = cursor.fetchall()

    # Daily sales overview
    cursor.execute("""
        SELECT fs.date_key,
               SUM(fs.total_amount) AS total_revenue,
               COUNT(DISTINCT fs.order_id) AS total_orders,
               SUM(fs.quantity) AS total_quantity
        FROM fact_sales fs
        GROUP BY fs.date_key
    """)
    summaries['daily_sales'] = cursor.fetchall()

    cursor.close()
    return summaries


def publish_summaries(producer, summaries):
    """Publish computed summaries to Kafka topic."""
    for summary_type, rows in summaries.items():
        for row in rows:
            # Convert Decimal to float for JSON serialization
            clean_row = {}
            for k, v in row.items():
                if hasattr(v, 'is_finite'):  # Decimal
                    clean_row[k] = float(v)
                else:
                    clean_row[k] = v
            msg = json.dumps({'type': summary_type, 'data': clean_row})
            producer.send('summary-data', msg.encode())

    producer.flush()
    total = sum(len(rows) for rows in summaries.values())
    print(f"  Published {total} summary records to 'summary-data' topic")


if __name__ == '__main__':
    print("=" * 50)
    print("Summary Producer")
    print("=" * 50)

    # Wait for db-load-complete trigger (optional — can run directly)
    print("\nComputing aggregations from MySQL...")

    conn = mysql.connector.connect(
        host=config.MYSQL_HOST,
        port=config.MYSQL_PORT,
        database=config.MYSQL_DATABASE,
        user=config.MYSQL_USER,
        password=config.MYSQL_PASSWORD
    )

    summaries = compute_mysql_summaries(conn)
    conn.close()

    print(f"  monthly_category: {len(summaries['monthly_category'])} rows")
    print(f"  quarterly_country: {len(summaries['quarterly_country'])} rows")
    print(f"  daily_sales: {len(summaries['daily_sales'])} rows")

    producer = KafkaProducer(
        bootstrap_servers=config.KAFKA_BOOTSTRAP_SERVERS,
        api_version=(2, 0, 2)
    )

    publish_summaries(producer, summaries)

    # Send completion trigger
    producer.send('summary-complete', b'summaries computed')
    producer.flush()
    producer.close()
    print("\nSUMMARY COMPUTATION COMPLETE EVENT SENT")
