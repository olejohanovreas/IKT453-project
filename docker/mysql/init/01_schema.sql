-- Star Schema DDL for E-Commerce Data Warehouse

USE ecommerce_dw;

-- ── Dimension: Date ──
CREATE TABLE dim_date (
    date_key      INT PRIMARY KEY,           -- YYYYMMDD format
    full_date     DATE NOT NULL,
    day_of_week   VARCHAR(10) NOT NULL,
    day_of_month  INT NOT NULL,
    month         INT NOT NULL,
    month_name    VARCHAR(10) NOT NULL,
    quarter       INT NOT NULL,
    year          INT NOT NULL,
    is_weekend    BOOLEAN NOT NULL
);

-- ── Dimension: Product ──
CREATE TABLE dim_product (
    product_key   INT AUTO_INCREMENT PRIMARY KEY,
    stock_code    VARCHAR(20) NOT NULL,
    description   VARCHAR(255),
    category      VARCHAR(100) NOT NULL,
    UNIQUE KEY uk_stock_code (stock_code)
);

-- ── Dimension: Customer ──
CREATE TABLE dim_customer (
    customer_key  INT AUTO_INCREMENT PRIMARY KEY,
    customer_id   VARCHAR(20) NOT NULL,
    country       VARCHAR(100) NOT NULL,
    region        VARCHAR(50) NOT NULL,
    UNIQUE KEY uk_customer_id (customer_id)
);

-- ── Fact: Sales ──
CREATE TABLE fact_sales (
    sale_id       INT AUTO_INCREMENT PRIMARY KEY,
    order_id      VARCHAR(20) NOT NULL,
    product_key   INT NOT NULL,
    customer_key  INT NOT NULL,
    date_key      INT NOT NULL,
    quantity      INT NOT NULL,
    unit_price    DECIMAL(10,2) NOT NULL,
    total_amount  DECIMAL(12,2) NOT NULL,
    FOREIGN KEY (product_key)  REFERENCES dim_product(product_key),
    FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
    FOREIGN KEY (date_key)     REFERENCES dim_date(date_key),
    INDEX idx_order_id (order_id),
    INDEX idx_date_key (date_key),
    INDEX idx_product_key (product_key),
    INDEX idx_customer_key (customer_key)
);

-- Grant privileges to application user
GRANT ALL PRIVILEGES ON ecommerce_dw.* TO 'dwuser'@'%';
FLUSH PRIVILEGES;
