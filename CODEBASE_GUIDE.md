# Codebase Guide

This document explains how the project works end to end, what each module is responsible for, and how the pieces fit together.

## 1. What This Project Is

This repository is an e-commerce data warehouse project built around one dataset and three different storage models:

- MySQL for a classic star-schema warehouse
- MongoDB for denormalized document storage
- Cassandra for query-driven tables
- Kafka for moving sales records through the pipeline
- Dash/Plotly for the web UI

The main idea is:

```text
Raw retail file
  -> cleaning and transformation
  -> Kafka event stream
  -> MySQL / MongoDB / Cassandra loaders
  -> summary tables / collections
  -> Dash dashboard
```

This means the project is both:

- a data engineering pipeline
- a comparison of how the same business questions are answered on three different backends

## 2. The Fast Mental Model

If you want one short explanation to hold in your head, use this:

1. A raw Excel or CSV retail dataset is placed in `data/raw/`.
2. `etl/cleaning.py` cleans it and creates warehouse-style CSV outputs.
3. `etl/data_producer.py` publishes the cleaned sales rows to Kafka.
4. Three consumer scripts read the same sales stream and store it differently:
   - MySQL stores dimensions plus a fact table
   - MongoDB stores embedded sales documents
   - Cassandra writes each sale into multiple query-specific tables
5. `etl/summary_producer.py` computes aggregated summary data from MySQL.
6. `etl/summary_consumer.py` copies those summaries into all three databases.
7. `frontend/app.py` serves a Dash app that lets you explore each backend and compare them.

## 3. Important Concepts in This Repo

### ETL

ETL means `Extract, Transform, Load`.

- Extract: read the raw retail dataset
- Transform: clean it, standardize columns, derive categories and regions, create date keys
- Load: store the transformed data in the databases

### Fact vs Dimension

In the MySQL warehouse model:

- dimensions describe business entities such as product, customer, and date
- the fact table stores measurable events such as quantity sold and total amount

### Denormalized Document

In MongoDB, one sales document already contains embedded `date`, `customer`, and `product` data, so the frontend can aggregate directly without joins.

### Query-Driven Modeling

In Cassandra, tables are not designed around normalization. They are designed around the questions you want to answer efficiently. One sales row is written into multiple tables because each table supports a different access pattern.

### Summary Tables

The summary layer stores pre-aggregated data such as:

- monthly revenue by category
- quarterly revenue by country
- daily sales totals

These summaries make dashboard queries faster and simplify Cassandra access.

## 4. Directory-Level Map

| Path | Purpose |
| --- | --- |
| `docker/` | Docker Compose plus database initialization scripts |
| `etl/` | All extract-transform-load logic and pipeline orchestration |
| `frontend/` | Dash web app, callbacks, layouts, and DB client adapters |
| `sql/` | Reference SQL copies and business query examples |
| `requirements.txt` | Python dependencies |
| `Makefile` | Convenience commands for local development |

## 5. End-to-End Runtime Flow

This is the real execution flow when you run the project.

### Step 1: Start infrastructure

`make up` starts the services defined in `docker/docker-compose.yml`.

Services:

- MySQL
- PHPMyAdmin
- MongoDB
- Cassandra
- Zookeeper
- Kafka broker

Important detail:

- MySQL and MongoDB use container init scripts mounted into their standard startup directories.
- Cassandra does not have the same automatic init flow here, so it is initialized later by Python code.

### Step 2: Prepare the databases

`make init-dbs` runs `etl/prepare_dbs.py`.

That script:

- waits for MySQL, MongoDB, and Cassandra to become reachable
- manually runs the Cassandra schema file
- verifies that all expected tables and collections exist

Important detail:

- MySQL schema is created by Docker init scripts
- MongoDB collections and indexes are created by Docker init scripts
- Cassandra schema is created by `prepare_dbs.py`

### Step 3: Clean the raw input data

`make etl-clean` runs `etl/cleaning.py`.

This script:

- reads the first `.xlsx` or `.csv` file found in `data/raw/`
- standardizes column names
- renames dataset columns into the expected warehouse names
- drops rows missing critical fields
- removes cancelled invoices
- removes rows with non-positive quantity or price
- parses dates
- computes `date_key`
- computes `total_amount`
- derives `category` from description keywords
- derives `region` from country

Then it builds and saves:

- `dim_product.csv`
- `dim_customer.csv`
- `dim_date.csv`
- `fact_sales.csv`
- `cleaned_sales.csv`
- `sample_sales.csv`

Important detail:

- `cleaned_sales.csv` is the denormalized row-level source used by the Kafka producer.
- `fact_sales.csv` is mostly a warehouse-style export, but the database loads do not read it directly.

### Step 4: Publish sales rows to Kafka

`make etl-produce` runs `etl/data_producer.py`.

This script:

- optionally publishes dimension CSVs to `dim-product`, `dim-customer`, and `dim-date`
- publishes row-level cleaned sales data to `sales-data`
- sends a `data-load-complete` event when done

Important detail:

- The dimension topics are produced, but the database consumers mostly load dimensions/reference data from CSV files directly rather than consuming those Kafka dimension topics.

### Step 5: Load MySQL

`etl/mysql_consumer.py` loads the relational warehouse.

It does two main things:

1. Loads dimensions from cleaned CSV files into:
   - `dim_date`
   - `dim_product`
   - `dim_customer`
2. Consumes `sales-data` from Kafka and inserts rows into `fact_sales`

This is the most traditional warehouse implementation in the repo.

Important detail:

- `etl/run_pipeline.py` runs the three consumers sequentially rather than in parallel. The comment in that file says this is to avoid Kafka offset issues during the scripted full-pipeline run.

### Step 6: Load MongoDB

`etl/mongo_consumer.py` loads MongoDB.

It:

- loads `products` and `customers` reference collections from CSV
- consumes `sales-data`
- builds one embedded document per sales row
- inserts those documents into `sales`

Each sales document contains nested `date`, `customer`, and `product` objects.

### Step 7: Load Cassandra

`etl/cassandra_consumer.py` loads Cassandra.

It:

- builds product and customer lookups from CSV files
- consumes `sales-data`
- parses date fields
- writes each sales row into multiple tables

One incoming sale becomes inserts into:

- `sales_by_date_category`
- `sales_by_country`
- `sales_by_product`

This is a key Cassandra idea: duplicate writes are accepted so reads can be shaped around query needs.

### Step 8: Compute summaries

`etl/summary_producer.py` computes the summary layer.

It:

- connects to MySQL
- runs aggregate queries against the warehouse tables
- publishes summary rows to Kafka topic `summary-data`

Important detail:

- Even though the docstring mentions a trigger pattern, the current implementation does not actually wait for a Kafka trigger before computing. It runs directly when the script is executed.

### Step 9: Load summaries into all databases

`etl/summary_consumer.py` consumes `summary-data` and writes the summary rows into:

- MySQL summary tables
- MongoDB summary collections
- Cassandra summary tables

Important detail:

- MySQL summaries are computed from MySQL and then written back into MySQL through the summary pipeline. In other words, MySQL is both the source of the summary computation and one of the targets.

### Step 10: Serve the frontend

`make frontend` runs `frontend/app.py`.

The Dash app provides:

- an overview tab
- a MySQL explorer
- a MongoDB explorer
- a Cassandra explorer
- a comparison tab

## 6. How the Same Data Looks in Each Backend

### MySQL

MySQL uses a star schema:

- `dim_date`
- `dim_product`
- `dim_customer`
- `fact_sales`

This is the most canonical warehouse model in the project.

Pros in this repo:

- easy to express business questions with SQL joins
- acts as the basis for summary generation
- closest match to textbook data warehouse design

### MongoDB

MongoDB uses one main sales collection where each row looks conceptually like:

```json
{
  "order_id": "...",
  "date": { "...": "..." },
  "customer": { "...": "..." },
  "product": { "...": "..." },
  "quantity": 1,
  "unit_price": 10.0,
  "total_amount": 10.0
}
```

Pros in this repo:

- no joins needed for most dashboard questions
- aggregation pipelines map nicely to grouped analytics
- embedded structure makes the document self-contained

### Cassandra

Cassandra uses multiple tables, each optimized for a query pattern:

- `sales_by_date_category`
- `sales_by_country`
- `sales_by_product`
- summary tables for pre-aggregated access

Pros in this repo:

- supports fast reads when the query matches the partition design
- demonstrates access-pattern-first modeling

Tradeoff in this repo:

- some analytical questions are easier in SQL or MongoDB than in raw CQL
- the frontend sometimes reads broader Cassandra datasets and finishes the aggregation in pandas

## 7. One Sales Row's Journey Through the System

Imagine one cleaned sales row:

```text
invoice_no = 536365
stock_code = 85123A
customer_id = 17850
date_key = 20101201
quantity = 6
unit_price = 2.55
total_amount = 15.30
```

That one row is used in different ways:

- in MySQL it becomes one `fact_sales` row linked to dimension keys
- in MongoDB it becomes one `sales` document with embedded date, product, and customer info
- in Cassandra it becomes multiple inserts across query-specific tables
- in summary generation it contributes to monthly, quarterly, and daily aggregates

This is the central teaching point of the repo: one business event, multiple storage representations.

## 8. Frontend Architecture

The frontend is deliberately split into small layers.

### App shell

`frontend/app.py`:

- creates the Dash app
- registers the Bootstrap theme and asset folder
- imports all callback modules so their decorators register
- switches page content based on the active tab

### Layout modules

Each layout module defines the static structure of one page:

- `frontend/layouts/overview.py`
- `frontend/layouts/mysql_explorer.py`
- `frontend/layouts/mongo_explorer.py`
- `frontend/layouts/cassandra_explorer.py`
- `frontend/layouts/comparison.py`

These files mostly create:

- dropdowns
- graphs
- placeholders for tables or summary cards

### Callback modules

Each callback module reacts to user input and populates the layout:

- `frontend/callbacks/overview_callbacks.py`
- `frontend/callbacks/mysql_callbacks.py`
- `frontend/callbacks/mongo_callbacks.py`
- `frontend/callbacks/cassandra_callbacks.py`
- `frontend/callbacks/comparison_callbacks.py`

These callbacks:

- read the selected query
- call the matching DB client function
- build Plotly figures
- render a Dash data table

### DB client modules

The DB client layer is the backend adapter layer:

- `frontend/db/mysql_client.py`
- `frontend/db/mongo_client.py`
- `frontend/db/cassandra_client.py`

All three expose similarly named functions such as:

- `revenue_by_category_year()`
- `top_customers()`
- `geographic_distribution()`
- `monthly_sales_trend()`
- `seasonal_comparison()`

That common naming is what makes the comparison page possible.

## 9. Query Strategy by Backend

The comparison tab only works because the three client modules present a similar Python interface while hiding different query languages underneath.

### MySQL client

Uses SQL with joins against the warehouse tables.

Best example:

- `revenue_by_category_year()` joins `fact_sales`, `dim_product`, and `dim_date`

### MongoDB client

Uses aggregation pipelines over embedded document fields.

Best example:

- group by `product.category` and `date.year`

### Cassandra client

Uses a mix of:

- direct reads from summary tables
- broader reads from query-specific tables
- pandas grouping and sorting in Python

Important detail:

- This means Cassandra comparison results include more client-side processing than MySQL or MongoDB for some queries.

## 10. Important Design Decisions and Consequences

### MySQL is effectively the canonical analytics source

The project compares three backends, but the summary layer is computed from MySQL first. That makes MySQL the most authoritative analytical source in the current implementation.

### Kafka is used more for the sales stream than for dimensions

Dimension topics are published, but the load scripts mostly read dimension/reference CSVs directly. The practical pipeline is therefore centered on `sales-data`.

### The comparison tab measures app-level timing

The comparison page times the full client call from Python, not just raw database server execution. That means timings include connection setup and some data shaping overhead.

### The overview tab uses MySQL

The overview callbacks read from `mysql_client`, so the landing page is not a cross-database consensus view. It is a MySQL-based overview.

### Cassandra is intentionally less flexible for ad hoc analytics

That is not a bug in the repo. It is part of the lesson. Cassandra is strongest when queries match the table design, not when arbitrary ad hoc grouping is needed.

## 11. File-by-File Reference

This section lists every code and SQL file in the repository and what it is there for.

### Root files

| File | Role |
| --- | --- |
| [`README.md`](README.md) | Project overview, quick-start instructions, architecture summary |
| [`Makefile`](Makefile) | Convenience wrappers around Docker, ETL, and frontend commands |
| [`requirements.txt`](requirements.txt) | Python dependencies for ETL, DB clients, Kafka, and Dash |
| [`CODEBASE_GUIDE.md`](CODEBASE_GUIDE.md) | This learning guide |

### Docker and init scripts

| File | Role |
| --- | --- |
| [`docker/docker-compose.yml`](docker/docker-compose.yml) | Starts MySQL, MongoDB, Cassandra, Kafka, Zookeeper, and PHPMyAdmin |
| [`docker/mysql/init/01_schema.sql`](docker/mysql/init/01_schema.sql) | Creates the MySQL star schema and grants app privileges |
| [`docker/mysql/init/02_summary_tables.sql`](docker/mysql/init/02_summary_tables.sql) | Creates MySQL summary tables |
| [`docker/mongo/init/init-mongo.js`](docker/mongo/init/init-mongo.js) | Creates MongoDB collections and indexes |
| [`docker/cassandra/init/init-cassandra.cql`](docker/cassandra/init/init-cassandra.cql) | Defines Cassandra keyspace, query-driven tables, and summary tables |

### Reference SQL

| File | Role |
| --- | --- |
| [`sql/star_schema.sql`](sql/star_schema.sql) | Reference copy of the MySQL star schema |
| [`sql/summary_tables.sql`](sql/summary_tables.sql) | Reference SQL for refreshing summary tables from MySQL facts and dimensions |
| [`sql/decision_support_queries.sql`](sql/decision_support_queries.sql) | Reference versions of the business analytics queries used in the project |

### ETL package

| File | Role |
| --- | --- |
| [`etl/__init__.py`](etl/__init__.py) | Empty package marker |
| [`etl/config.py`](etl/config.py) | Central configuration for hosts, ports, credentials, and data paths |
| [`etl/prepare_dbs.py`](etl/prepare_dbs.py) | Waits for DBs, initializes Cassandra, and verifies schemas |
| [`etl/cleaning.py`](etl/cleaning.py) | Reads raw data, cleans it, derives fields, and writes cleaned CSV outputs |
| [`etl/data_producer.py`](etl/data_producer.py) | Publishes cleaned rows to Kafka |
| [`etl/mysql_consumer.py`](etl/mysql_consumer.py) | Loads MySQL dimensions and fact table |
| [`etl/mongo_consumer.py`](etl/mongo_consumer.py) | Builds embedded MongoDB sales documents and reference collections |
| [`etl/cassandra_consumer.py`](etl/cassandra_consumer.py) | Writes each sale into multiple Cassandra query tables |
| [`etl/summary_producer.py`](etl/summary_producer.py) | Computes summary aggregates from MySQL and publishes them to Kafka |
| [`etl/summary_consumer.py`](etl/summary_consumer.py) | Loads summary rows into MySQL, MongoDB, and Cassandra |
| [`etl/run_pipeline.py`](etl/run_pipeline.py) | Orchestrates the whole ETL flow step by step |

### Frontend package

| File | Role |
| --- | --- |
| [`frontend/__init__.py`](frontend/__init__.py) | Empty package marker |
| [`frontend/app.py`](frontend/app.py) | Dash app entry point and tab router |
| [`frontend/assets/style.css`](frontend/assets/style.css) | Small custom styling tweaks |

### Frontend DB adapters

| File | Role |
| --- | --- |
| [`frontend/db/__init__.py`](frontend/db/__init__.py) | Empty package marker |
| [`frontend/db/mysql_client.py`](frontend/db/mysql_client.py) | SQL queries for the MySQL explorer and overview page |
| [`frontend/db/mongo_client.py`](frontend/db/mongo_client.py) | MongoDB aggregation pipelines for the explorer and comparison views |
| [`frontend/db/cassandra_client.py`](frontend/db/cassandra_client.py) | CQL plus pandas post-processing for Cassandra analytics |

### Frontend layouts

| File | Role |
| --- | --- |
| [`frontend/layouts/__init__.py`](frontend/layouts/__init__.py) | Empty package marker |
| [`frontend/layouts/overview.py`](frontend/layouts/overview.py) | Overview tab layout with stats cards and charts |
| [`frontend/layouts/mysql_explorer.py`](frontend/layouts/mysql_explorer.py) | MySQL page layout |
| [`frontend/layouts/mongo_explorer.py`](frontend/layouts/mongo_explorer.py) | MongoDB page layout |
| [`frontend/layouts/cassandra_explorer.py`](frontend/layouts/cassandra_explorer.py) | Cassandra page layout |
| [`frontend/layouts/comparison.py`](frontend/layouts/comparison.py) | Side-by-side comparison page layout |

### Frontend callbacks

| File | Role |
| --- | --- |
| [`frontend/callbacks/__init__.py`](frontend/callbacks/__init__.py) | Empty package marker |
| [`frontend/callbacks/overview_callbacks.py`](frontend/callbacks/overview_callbacks.py) | Loads overview cards and charts from MySQL |
| [`frontend/callbacks/mysql_callbacks.py`](frontend/callbacks/mysql_callbacks.py) | Handles dropdown state and chart/table rendering for MySQL |
| [`frontend/callbacks/mongo_callbacks.py`](frontend/callbacks/mongo_callbacks.py) | Handles dropdown state and chart/table rendering for MongoDB |
| [`frontend/callbacks/cassandra_callbacks.py`](frontend/callbacks/cassandra_callbacks.py) | Handles dropdown state and chart/table rendering for Cassandra |
| [`frontend/callbacks/comparison_callbacks.py`](frontend/callbacks/comparison_callbacks.py) | Runs the same logical query against all three backends and times them |

## 12. How the Main Queries Map Across the System

The five main analytics questions are:

1. Revenue by category over time
2. Top customers by spend
3. Geographic sales distribution
4. Monthly sales trend
5. Seasonal comparison

These appear in several places:

- as SQL examples in `sql/decision_support_queries.sql`
- as MySQL SQL in `frontend/db/mysql_client.py`
- as MongoDB aggregation pipelines in `frontend/db/mongo_client.py`
- as Cassandra reads plus pandas reshaping in `frontend/db/cassandra_client.py`
- as dropdown options in the explorer layouts
- as callback branches in the frontend callback modules

That repeated structure is intentional. It makes it easier to compare how the same business question looks in different database paradigms.

## 13. Common Development Commands

| Command | What it does |
| --- | --- |
| `make install` | Install Python dependencies |
| `make up` | Start Docker services |
| `make down` | Stop Docker services |
| `make logs` | Follow Docker logs |
| `make status` | Show Docker service status |
| `make init-dbs` | Wait for services and prepare database schemas |
| `make etl-clean` | Clean and transform the raw data |
| `make etl-produce` | Publish cleaned data to Kafka |
| `make etl-consume-mysql` | Load only MySQL from the Kafka sales topic |
| `make etl-consume-mongo` | Load only MongoDB from the Kafka sales topic |
| `make etl-consume-cassandra` | Load only Cassandra from the Kafka sales topic |
| `make etl-consume` | Run all three consumers |
| `make etl-summary` | Compute and load summaries |
| `make etl-full` | Run the whole ETL pipeline |
| `make etl-full-skip-clean` | Run the full pipeline but reuse existing cleaned CSV outputs |
| `make frontend` | Start the Dash app |
| `make reset` | Remove containers and volumes, and clear cleaned data |

## 14. Best Reading Order If You Are Learning the Repo

If you want to understand the codebase efficiently, read in this order:

1. `README.md`
2. `etl/run_pipeline.py`
3. `etl/cleaning.py`
4. `docker/mysql/init/01_schema.sql`
5. `docker/mongo/init/init-mongo.js`
6. `docker/cassandra/init/init-cassandra.cql`
7. `etl/data_producer.py`
8. `etl/mysql_consumer.py`
9. `etl/mongo_consumer.py`
10. `etl/cassandra_consumer.py`
11. `etl/summary_producer.py`
12. `etl/summary_consumer.py`
13. `frontend/app.py`
14. one layout file, one callback file, and one DB client file for the backend you want to study
15. `frontend/callbacks/comparison_callbacks.py`

That order works well because it goes from:

- overall flow
- to transformation logic
- to storage models
- to dashboard behavior

## 15. Final Summary

At a high level, this repo is teaching one big lesson:

The same business data can be modeled and queried in very different ways depending on the database.

This project shows that by:

- cleaning one shared input dataset
- loading it into three backend styles
- asking the same dashboard questions of each
- comparing the results and timing side by side

If you keep just three truths in mind while reading the code, use these:

1. `etl/cleaning.py` defines what the data becomes.
2. the three consumer scripts define how each database thinks about that data.
3. the frontend DB clients define how the dashboard turns those storage models back into business answers.
