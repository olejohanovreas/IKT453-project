-- ============================================================
-- Batch Job SQL: Populate Pre-Aggregated Summary Tables
-- Run as a scheduled batch job after data warehouse load
-- ============================================================

USE ecommerce_dw;

-- ─── Refresh: Monthly Sales by Category ─────────────────────
REPLACE INTO summary_monthly_category
    (year, month, category, total_revenue, total_quantity, order_count, avg_order_value)
SELECT
    dd.year,
    dd.month,
    dp.category,
    SUM(fs.total_amount) AS total_revenue,
    SUM(fs.quantity) AS total_quantity,
    COUNT(DISTINCT fs.order_id) AS order_count,
    ROUND(AVG(fs.total_amount), 2) AS avg_order_value
FROM fact_sales fs
JOIN dim_date dd ON fs.date_key = dd.date_key
JOIN dim_product dp ON fs.product_key = dp.product_key
GROUP BY dd.year, dd.month, dp.category;


-- ─── Refresh: Quarterly Sales by Country ────────────────────
REPLACE INTO summary_quarterly_country
    (year, quarter, country, total_revenue, total_quantity, customer_count)
SELECT
    dd.year,
    dd.quarter,
    dc.country,
    SUM(fs.total_amount) AS total_revenue,
    SUM(fs.quantity) AS total_quantity,
    COUNT(DISTINCT dc.customer_id) AS customer_count
FROM fact_sales fs
JOIN dim_date dd ON fs.date_key = dd.date_key
JOIN dim_customer dc ON fs.customer_key = dc.customer_key
GROUP BY dd.year, dd.quarter, dc.country;


-- ─── Refresh: Daily Sales Overview ──────────────────────────
REPLACE INTO summary_daily_sales
    (date_key, total_revenue, total_orders, total_quantity)
SELECT
    fs.date_key,
    SUM(fs.total_amount) AS total_revenue,
    COUNT(DISTINCT fs.order_id) AS total_orders,
    SUM(fs.quantity) AS total_quantity
FROM fact_sales fs
GROUP BY fs.date_key;
