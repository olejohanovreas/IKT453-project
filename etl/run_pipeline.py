#!/usr/bin/env python3
"""
Pipeline orchestrator: runs all ETL steps in sequence.
Usage: python run_pipeline.py [--skip-clean] [--sample]
"""

import os
import sys
import subprocess
import argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ETL_DIR = os.path.dirname(os.path.abspath(__file__))


def run_step(name, script):
    """Run a pipeline step and check for errors."""
    print(f"\n{'='*60}")
    print(f"STEP: {name}")
    print(f"{'='*60}")
    result = subprocess.run(
        [sys.executable, os.path.join(ETL_DIR, script)],
        cwd=ETL_DIR
    )
    if result.returncode != 0:
        print(f"\nERROR: {name} failed with exit code {result.returncode}")
        sys.exit(1)
    print(f"\n{name} completed successfully.")


def main():
    parser = argparse.ArgumentParser(description='Run the full ETL pipeline')
    parser.add_argument('--skip-clean', action='store_true',
                        help='Skip data cleaning (use existing cleaned data)')
    parser.add_argument('--skip-prepare', action='store_true',
                        help='Skip database preparation')
    args = parser.parse_args()

    print("=" * 60)
    print("E-Commerce Data Warehouse ETL Pipeline")
    print("=" * 60)

    # Step 1: Prepare databases
    if not args.skip_prepare:
        run_step("Prepare Databases", "prepare_dbs.py")

    # Step 2: Clean data
    if not args.skip_clean:
        run_step("Clean Data", "cleaning.py")

    # Step 3: Produce data to Kafka
    run_step("Kafka Producer", "data_producer.py")

    # Step 4: Consume into all databases (run sequentially to avoid Kafka offset issues)
    run_step("MySQL Consumer", "mysql_consumer.py")
    run_step("MongoDB Consumer", "mongo_consumer.py")
    run_step("Cassandra Consumer", "cassandra_consumer.py")

    # Step 5: Compute and load summaries
    run_step("Summary Producer", "summary_producer.py")
    run_step("Summary Consumer", "summary_consumer.py")

    print("\n" + "=" * 60)
    print("PIPELINE COMPLETE")
    print("=" * 60)
    print("\nAll data loaded into MySQL, MongoDB, and Cassandra.")
    print("Summary tables populated in all three databases.")
    print("\nStart the frontend: python frontend/app.py")


if __name__ == '__main__':
    main()
