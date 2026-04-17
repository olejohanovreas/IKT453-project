-- Pre-Aggregated Summary Tables

USE ecommerce_dw;

-- Monthly sales by product category
CREATE TABLE summary_monthly_category (
    year          INT NOT NULL,
    month         INT NOT NULL,
    category      VARCHAR(100) NOT NULL,
    total_revenue DECIMAL(14,2) NOT NULL DEFAULT 0,
    total_quantity INT NOT NULL DEFAULT 0,
    order_count   INT NOT NULL DEFAULT 0,
    avg_order_value DECIMAL(10,2) NOT NULL DEFAULT 0,
    PRIMARY KEY (year, month, category)
);

-- Quarterly sales by country
CREATE TABLE summary_quarterly_country (
    year          INT NOT NULL,
    quarter       INT NOT NULL,
    country       VARCHAR(100) NOT NULL,
    total_revenue DECIMAL(14,2) NOT NULL DEFAULT 0,
    total_quantity INT NOT NULL DEFAULT 0,
    customer_count INT NOT NULL DEFAULT 0,
    PRIMARY KEY (year, quarter, country)
);

-- Daily sales overview
CREATE TABLE summary_daily_sales (
    date_key      INT PRIMARY KEY,
    total_revenue DECIMAL(14,2) NOT NULL DEFAULT 0,
    total_orders  INT NOT NULL DEFAULT 0,
    total_quantity INT NOT NULL DEFAULT 0
);
