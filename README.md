# E-Commerce Data Warehouse

IKT553 project: Data Warehouse with three backend implementations (MySQL, MongoDB, Cassandra), Dockerized with Kafka streaming and a Dash web dashboard.

## Architecture

```
CSV Data → Cleaning → Kafka → MySQL / MongoDB / Cassandra → Dash Dashboard
```

- **MySQL**: Star schema (fact_sales + dim_date, dim_product, dim_customer)
- **MongoDB**: Denormalized embedded documents
- **Cassandra**: Query-driven table design (one table per access pattern)
- **Kafka**: Multi-topic streaming pipeline with event-driven triggers
- **Frontend**: Dash/Plotly with tabbed UI for all three backends + comparison view

## Quick Start

### 1. Setup
```bash
pip install -r requirements.txt
```

### 2. Start Docker services
```bash
make up
# Wait ~60s for Cassandra to be ready, then:
make init-dbs
```

### 3. Prepare data
Download the [Online Retail II](https://www.kaggle.com/datasets/lakshmi25npathi/online-retail-dataset) dataset and place the `.xlsx` file in `data/raw/`.

```bash
make etl-clean
```

### 4. Run ETL pipeline
```bash
make etl-full
# Or step by step:
make etl-produce
make etl-consume
make etl-summary
```

### 5. Start dashboard
```bash
make frontend
# Open http://localhost:8050
```

## Docker Services

| Service | Port | Purpose |
|---------|------|---------|
| MySQL | 3306 | Relational star schema DW |
| MongoDB | 27017 | Document-based DW |
| Cassandra | 9042 | Column-family DW |
| Kafka | 29092 | Message streaming |
| Zookeeper | 2181 | Kafka coordinator |
| PHPMyAdmin | 8081 | MySQL web UI |

## Dashboard Tabs

- **Overview**: Revenue stats, trend chart, category breakdown
- **MySQL**: Interactive queries against the star schema
- **MongoDB**: Same queries via aggregation pipelines
- **Cassandra**: Same queries via CQL on query-driven tables
- **Comparison**: Side-by-side results with execution time comparison

## Decision Support Queries

1. Revenue by product category over time (drill-down: year → month)
2. Top 10 customers by total spend
3. Geographic sales distribution
4. Monthly sales trend
5. Seasonal comparison (Q1 vs Q4)

## Project Structure

```
project/
├── docker/          # Docker Compose + DB init scripts
├── data/            # Raw, cleaned, and sample data
├── etl/             # ETL pipeline (cleaning, Kafka, DB loaders)
├── sql/             # Reference SQL (schema, queries, summaries)
├── frontend/        # Dash web application
├── Makefile         # Convenience commands
└── requirements.txt
```
