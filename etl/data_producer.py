#!/usr/bin/env python3
"""
Kafka producer: reads cleaned sales data and publishes to Kafka topic.
Follows DELab7 pattern — row-by-row production with delays.
"""

import os
import sys
import json
import csv
from time import sleep
from kafka import KafkaProducer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config


def produce_dimension_data(producer, dim_file, topic):
    """Produce dimension data to a Kafka topic."""
    filepath = os.path.join(config.DATA_CLEANED_DIR, dim_file)
    if not os.path.exists(filepath):
        print(f"  Warning: {filepath} not found, skipping.")
        return 0

    count = 0
    with open(filepath, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            msg = json.dumps(row)
            producer.send(topic, msg.encode())
            count += 1

    producer.flush()
    print(f"  Produced {count} records to topic '{topic}'")
    return count


def produce_sales_data(producer, topic='sales-data', delay=0.01):
    """
    Produce cleaned sales data to Kafka, row by row.
    Uses a small delay to simulate streaming (as in DELab7).
    """
    filepath = os.path.join(config.DATA_CLEANED_DIR, 'cleaned_sales.csv')
    if not os.path.exists(filepath):
        print(f"Error: {filepath} not found. Run cleaning.py first.")
        sys.exit(1)

    count = 0
    with open(filepath, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            msg = json.dumps(row)
            producer.send(topic, msg.encode())
            count += 1

            if count % 1000 == 0:
                print(f"  Produced {count} records...")
                producer.flush()

            if delay > 0 and count <= 100:
                # Only delay first 100 records for demo effect
                sleep(delay)

    producer.flush()
    print(f"\nDone: produced {count} total records to topic '{topic}'")
    return count


if __name__ == '__main__':
    print("=" * 50)
    print("Starting Kafka data producer...")
    print("=" * 50)

    producer = KafkaProducer(
        bootstrap_servers=config.KAFKA_BOOTSTRAP_SERVERS,
        api_version=(2, 0, 2)
    )

    # Produce dimension data first
    print("\nProducing dimension data...")
    produce_dimension_data(producer, 'dim_product.csv', 'dim-product')
    produce_dimension_data(producer, 'dim_customer.csv', 'dim-customer')
    produce_dimension_data(producer, 'dim_date.csv', 'dim-date')

    # Produce sales (fact) data
    print("\nProducing sales data...")
    produce_sales_data(producer, 'sales-data', delay=0.0)

    # Send completion trigger (DELab7 pattern)
    producer.send('data-load-complete', b'all data produced')
    producer.flush()
    print("\nDATA LOAD COMPLETE EVENT SENT")

    producer.close()
