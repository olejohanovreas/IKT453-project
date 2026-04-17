-- Cassandra schema for E-Commerce Data Warehouse
-- Query-driven table design: each table optimized for one access pattern

CREATE KEYSPACE IF NOT EXISTS ecommerce_dw
WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

USE ecommerce_dw;

-- Table 1: Sales by date and category
-- Query: "Monthly revenue by product category"
CREATE TABLE IF NOT EXISTS sales_by_date_category (
    year         INT,
    month        INT,
    category     TEXT,
    order_id     TEXT,
    stock_code   TEXT,
    description  TEXT,
    customer_id  TEXT,
    country      TEXT,
    quantity     INT,
    unit_price   DECIMAL,
    total_amount DECIMAL,
    PRIMARY KEY ((year, month), category, order_id, stock_code)
) WITH CLUSTERING ORDER BY (category ASC, order_id ASC, stock_code ASC);

-- Table 2: Sales by country
-- Query: "Sales by geography per quarter"
CREATE TABLE IF NOT EXISTS sales_by_country (
    country      TEXT,
    year         INT,
    quarter      INT,
    order_id     TEXT,
    stock_code   TEXT,
    category     TEXT,
    quantity     INT,
    total_amount DECIMAL,
    customer_id  TEXT,
    PRIMARY KEY ((country), year, quarter, order_id, stock_code)
) WITH CLUSTERING ORDER BY (year DESC, quarter DESC, order_id ASC, stock_code ASC);

-- Table 3: Sales by product
-- Query: "Top products by revenue within a category"
CREATE TABLE IF NOT EXISTS sales_by_product (
    category     TEXT,
    stock_code   TEXT,
    description  TEXT,
    year         INT,
    order_id     TEXT,
    quantity     INT,
    total_amount DECIMAL,
    customer_id  TEXT,
    country      TEXT,
    PRIMARY KEY ((category), stock_code, year, order_id)
) WITH CLUSTERING ORDER BY (stock_code ASC, year DESC, order_id ASC);

-- Summary: Monthly category aggregates
CREATE TABLE IF NOT EXISTS summary_monthly_category (
    year          INT,
    month         INT,
    category      TEXT,
    total_revenue DECIMAL,
    total_quantity INT,
    order_count   INT,
    PRIMARY KEY ((year), month, category)
) WITH CLUSTERING ORDER BY (month ASC, category ASC);

-- Summary: Quarterly country aggregates
CREATE TABLE IF NOT EXISTS summary_quarterly_country (
    year          INT,
    quarter       INT,
    country       TEXT,
    total_revenue DECIMAL,
    total_quantity INT,
    customer_count INT,
    PRIMARY KEY ((year), quarter, country)
) WITH CLUSTERING ORDER BY (quarter ASC, country ASC);

-- Summary: Daily sales overview
CREATE TABLE IF NOT EXISTS summary_daily_sales (
    date_key      INT PRIMARY KEY,
    total_revenue DECIMAL,
    total_orders  INT,
    total_quantity INT
);
