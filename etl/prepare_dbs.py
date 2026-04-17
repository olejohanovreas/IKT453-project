"""
Prepare all databases: create schemas, tables, indexes.
Follows DELab7 pattern — run this before the ETL pipeline.

MySQL schema is auto-initialized by docker-entrypoint-initdb.d scripts.
This script handles Cassandra (which doesn't have auto-init) and verifies all DBs are ready.
"""

import time
import mysql.connector
from pymongo import MongoClient
from cassandra.cluster import Cluster
from cassandra.auth import PlainTextAuthProvider

import config


def wait_for_mysql(max_retries=30, delay=2):
    """Wait until MySQL is accepting connections."""
    print("Waiting for MySQL...")
    for i in range(max_retries):
        try:
            conn = mysql.connector.connect(
                host=config.MYSQL_HOST,
                port=config.MYSQL_PORT,
                user=config.MYSQL_USER,
                password=config.MYSQL_PASSWORD,
                database=config.MYSQL_DATABASE
            )
            conn.close()
            print("MySQL is ready.")
            return True
        except mysql.connector.Error:
            time.sleep(delay)
    raise ConnectionError("MySQL not available after retries")


def wait_for_mongo(max_retries=30, delay=2):
    """Wait until MongoDB is accepting connections."""
    print("Waiting for MongoDB...")
    for i in range(max_retries):
        try:
            client = MongoClient(
                host=config.MONGO_HOST,
                port=config.MONGO_PORT,
                username=config.MONGO_USER,
                password=config.MONGO_PASSWORD,
                authSource='admin',
                serverSelectionTimeoutMS=2000
            )
            client.admin.command('ping')
            client.close()
            print("MongoDB is ready.")
            return True
        except Exception:
            time.sleep(delay)
    raise ConnectionError("MongoDB not available after retries")


def wait_for_cassandra(max_retries=40, delay=3):
    """Wait until Cassandra is accepting connections (takes longer to start)."""
    print("Waiting for Cassandra...")
    for i in range(max_retries):
        try:
            cluster = Cluster([config.CASSANDRA_HOST], port=config.CASSANDRA_PORT)
            session = cluster.connect()
            session.shutdown()
            cluster.shutdown()
            print("Cassandra is ready.")
            return True
        except Exception:
            time.sleep(delay)
    raise ConnectionError("Cassandra not available after retries")


def init_cassandra():
    """Initialize Cassandra keyspace and tables from CQL script."""
    print("Initializing Cassandra schema...")
    cluster = Cluster([config.CASSANDRA_HOST], port=config.CASSANDRA_PORT)
    session = cluster.connect()

    cql_path = os.path.join(config.BASE_DIR, 'docker', 'cassandra', 'init', 'init-cassandra.cql')
    with open(cql_path, 'r') as f:
        lines = f.readlines()

    # Strip comments, then rejoin and split on semicolons
    clean_lines = []
    for line in lines:
        stripped = line.split('--')[0]  # remove inline comments
        clean_lines.append(stripped)
    full_text = ''.join(clean_lines)

    statements = [s.strip() for s in full_text.split(';') if s.strip()]
    for stmt in statements:
        try:
            session.execute(stmt)
            print(f"  OK: {stmt[:60]}...")
        except Exception as e:
            print(f"  Warning: {e}")

    session.shutdown()
    cluster.shutdown()
    print("Cassandra schema initialized.")


def verify_mysql():
    """Verify MySQL tables exist."""
    conn = mysql.connector.connect(
        host=config.MYSQL_HOST,
        port=config.MYSQL_PORT,
        user=config.MYSQL_USER,
        password=config.MYSQL_PASSWORD,
        database=config.MYSQL_DATABASE
    )
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES")
    tables = [row[0] for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    print(f"MySQL tables: {tables}")
    return tables


def verify_mongo():
    """Verify MongoDB collections exist."""
    client = MongoClient(
        host=config.MONGO_HOST,
        port=config.MONGO_PORT,
        username=config.MONGO_USER,
        password=config.MONGO_PASSWORD,
        authSource='admin'
    )
    db = client[config.MONGO_DATABASE]
    collections = db.list_collection_names()
    client.close()
    print(f"MongoDB collections: {collections}")
    return collections


def verify_cassandra():
    """Verify Cassandra tables exist."""
    cluster = Cluster([config.CASSANDRA_HOST], port=config.CASSANDRA_PORT)
    session = cluster.connect(config.CASSANDRA_KEYSPACE)
    rows = session.execute(
        "SELECT table_name FROM system_schema.tables WHERE keyspace_name = %s",
        [config.CASSANDRA_KEYSPACE]
    )
    tables = [row.table_name for row in rows]
    session.shutdown()
    cluster.shutdown()
    print(f"Cassandra tables: {tables}")
    return tables


if __name__ == '__main__':
    import os
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

    print("=" * 50)
    print("Preparing all databases...")
    print("=" * 50)

    # Wait for all databases to be ready
    wait_for_mysql()
    wait_for_mongo()
    wait_for_cassandra()

    # Cassandra needs manual schema init (no docker-entrypoint-initdb.d)
    init_cassandra()

    # Verify all schemas
    print("\n--- Verification ---")
    verify_mysql()
    verify_mongo()
    verify_cassandra()

    print("\nAll databases ready!")
