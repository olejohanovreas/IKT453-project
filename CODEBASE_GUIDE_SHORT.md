# Codebase Guide (Condensed)

This is the short version of the main guide. Use it when you want the flow and file roles quickly without the full explanation.

## What This Project Does

The project loads one retail dataset into three different database models and compares how they answer the same business questions.

Stack:

- MySQL: star-schema warehouse
- MongoDB: denormalized document store
- Cassandra: query-driven tables
- Kafka: event stream between transform and load stages
- Dash/Plotly: frontend dashboard

Core idea:

```text
Raw data -> clean/transform -> Kafka -> MySQL / MongoDB / Cassandra -> summaries -> dashboard
```

## The Main Flow

### 1. Infrastructure

- `docker/docker-compose.yml` starts MySQL, MongoDB, Cassandra, Kafka, Zookeeper, and PHPMyAdmin.
- MySQL and MongoDB run init scripts from `docker/.../init/`.
- Cassandra is initialized later by Python.

### 2. Database prep

- `etl/prepare_dbs.py` waits for the databases to be available.
- It manually executes `docker/cassandra/init/init-cassandra.cql`.
- It verifies that schemas and collections exist.

### 3. Cleaning

- `etl/cleaning.py` reads the raw `.xlsx` or `.csv` file in `data/raw/`.
- It standardizes columns, removes bad rows, derives `category`, `region`, `date_key`, and `total_amount`.
- It writes:
  - `dim_product.csv`
  - `dim_customer.csv`
  - `dim_date.csv`
  - `fact_sales.csv`
  - `cleaned_sales.csv`

### 4. Kafka production

- `etl/data_producer.py` publishes cleaned sales rows to Kafka topic `sales-data`.
- It also publishes dimension files, but those are not the main runtime path.

### 5. Database loads

- `etl/mysql_consumer.py`
  - loads dimensions into `dim_*`
  - loads sales into `fact_sales`
- `etl/mongo_consumer.py`
  - creates embedded sales documents
  - stores them in `sales`
- `etl/cassandra_consumer.py`
  - writes each sale into several tables:
    - `sales_by_date_category`
    - `sales_by_country`
    - `sales_by_product`

### 6. Summary layer

- `etl/summary_producer.py` computes aggregates from MySQL.
- `etl/summary_consumer.py` copies those summaries into all three databases.

Main summaries:

- monthly revenue by category
- quarterly revenue by country
- daily sales totals

### 7. Frontend

- `frontend/app.py` creates the Dash app and routes between tabs.
- Layout files define the page structure.
- Callback files react to UI input.
- DB client files query each backend.

## How the Backends Differ

### MySQL

Files:

- `docker/mysql/init/01_schema.sql`
- `frontend/db/mysql_client.py`

Model:

- normalized warehouse with `dim_date`, `dim_product`, `dim_customer`, `fact_sales`

Best for:

- classic SQL analytics
- joins
- serving as the base for summary computation

### MongoDB

Files:

- `docker/mongo/init/init-mongo.js`
- `frontend/db/mongo_client.py`

Model:

- one main `sales` collection with embedded `date`, `customer`, and `product` fields

Best for:

- direct aggregation without joins
- document-style analytics

### Cassandra

Files:

- `docker/cassandra/init/init-cassandra.cql`
- `frontend/db/cassandra_client.py`

Model:

- multiple denormalized tables, each optimized for a query pattern

Best for:

- access-pattern-specific reads

Tradeoff:

- some queries need summary tables or pandas post-processing in Python

## Why Summaries Exist

Summaries are pre-aggregated business results.

Instead of grouping raw sales rows every time, the app can read already-computed totals such as:

- revenue by month and category
- revenue by quarter and country
- totals by day

They exist for:

- speed
- simpler dashboard queries
- better Cassandra support
- shared results across all three backends

## Frontend Structure

Main pieces:

- `frontend/app.py`: app shell and tab switching
- `frontend/layouts/`: static UI structure for each page
- `frontend/callbacks/`: reacts to dropdowns/tabs and builds charts/tables
- `frontend/db/`: backend-specific query logic

Important pattern:

Each DB client exposes similarly named functions like:

- `revenue_by_category_year()`
- `top_customers()`
- `monthly_sales_trend()`

That shared interface is what makes the comparison tab work.

## What the `sql/` Folder Is

The `sql/` folder is reference material, not the runtime source.

- `sql/star_schema.sql`: reference copy of the MySQL schema
- `sql/summary_tables.sql`: reference SQL for summary refresh logic
- `sql/decision_support_queries.sql`: reference versions of the business queries

The real runtime implementation lives in:

- `docker/mysql/init/` for executable MySQL schema setup
- Python ETL scripts for summary generation
- `frontend/db/mysql_client.py` for MySQL dashboard queries

## Most Important Files

If you only read a few files, start here:

1. `etl/run_pipeline.py`
2. `etl/cleaning.py`
3. `docker/mysql/init/01_schema.sql`
4. `docker/mongo/init/init-mongo.js`
5. `docker/cassandra/init/init-cassandra.cql`
6. `etl/mysql_consumer.py`
7. `etl/mongo_consumer.py`
8. `etl/cassandra_consumer.py`
9. `etl/summary_producer.py`
10. `frontend/app.py`
11. one file from `frontend/db/`
12. one file from `frontend/callbacks/`

## One-Sentence Summary

This repo takes one cleaned sales dataset, stores it in three different database styles, and uses one dashboard to compare how those models answer the same analytics questions.
