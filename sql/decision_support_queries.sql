-- ============================================================
-- Decision Support Queries for E-Commerce Data Warehouse
-- All queries implemented for MySQL star schema
-- ============================================================

-- ─── Query 1: Revenue by Product Category Over Time ─────────
-- Supports drill-down: year → quarter → month
-- Year level
SELECT dp.category,
       dd.year,
       SUM(fs.total_amount) AS total_revenue,
       SUM(fs.quantity) AS total_quantity,
       COUNT(DISTINCT fs.order_id) AS order_count
FROM fact_sales fs
JOIN dim_product dp ON fs.product_key = dp.product_key
JOIN dim_date dd ON fs.date_key = dd.date_key
GROUP BY dp.category, dd.year
ORDER BY dd.year, total_revenue DESC;

-- Quarter level (drill-down from year)
SELECT dp.category,
       dd.year,
       dd.quarter,
       SUM(fs.total_amount) AS total_revenue,
       SUM(fs.quantity) AS total_quantity
FROM fact_sales fs
JOIN dim_product dp ON fs.product_key = dp.product_key
JOIN dim_date dd ON fs.date_key = dd.date_key
WHERE dd.year = 2010
GROUP BY dp.category, dd.year, dd.quarter
ORDER BY dd.quarter, total_revenue DESC;

-- Month level (drill-down from quarter)
SELECT dp.category,
       dd.year,
       dd.month,
       dd.month_name,
       SUM(fs.total_amount) AS total_revenue
FROM fact_sales fs
JOIN dim_product dp ON fs.product_key = dp.product_key
JOIN dim_date dd ON fs.date_key = dd.date_key
WHERE dd.year = 2010 AND dd.quarter = 4
GROUP BY dp.category, dd.year, dd.month, dd.month_name
ORDER BY dd.month, total_revenue DESC;


-- ─── Query 2: Top 10 Customers by Total Spend ──────────────
SELECT dc.customer_id,
       dc.country,
       dc.region,
       SUM(fs.total_amount) AS total_spend,
       COUNT(DISTINCT fs.order_id) AS order_count,
       AVG(fs.total_amount) AS avg_item_value
FROM fact_sales fs
JOIN dim_customer dc ON fs.customer_key = dc.customer_key
GROUP BY dc.customer_id, dc.country, dc.region
ORDER BY total_spend DESC
LIMIT 10;


-- ─── Query 3: Geographic Sales Distribution ─────────────────
-- Country level
SELECT dc.country,
       dc.region,
       SUM(fs.total_amount) AS total_revenue,
       COUNT(DISTINCT dc.customer_id) AS customer_count,
       COUNT(DISTINCT fs.order_id) AS order_count
FROM fact_sales fs
JOIN dim_customer dc ON fs.customer_key = dc.customer_key
GROUP BY dc.country, dc.region
ORDER BY total_revenue DESC;

-- Region level (roll-up)
SELECT dc.region,
       SUM(fs.total_amount) AS total_revenue,
       COUNT(DISTINCT dc.customer_id) AS customer_count
FROM fact_sales fs
JOIN dim_customer dc ON fs.customer_key = dc.customer_key
GROUP BY dc.region
ORDER BY total_revenue DESC;


-- ─── Query 4: Monthly Sales Trend ───────────────────────────
SELECT dd.year,
       dd.month,
       dd.month_name,
       SUM(fs.total_amount) AS monthly_revenue,
       COUNT(DISTINCT fs.order_id) AS monthly_orders,
       SUM(fs.quantity) AS monthly_quantity
FROM fact_sales fs
JOIN dim_date dd ON fs.date_key = dd.date_key
GROUP BY dd.year, dd.month, dd.month_name
ORDER BY dd.year, dd.month;


-- ─── Query 5: Seasonal Comparison (Q4 vs Q1) ───────────────
SELECT dd.year,
       dd.quarter,
       SUM(fs.total_amount) AS quarterly_revenue,
       COUNT(DISTINCT fs.order_id) AS quarterly_orders
FROM fact_sales fs
JOIN dim_date dd ON fs.date_key = dd.date_key
WHERE dd.quarter IN (1, 4)
GROUP BY dd.year, dd.quarter
ORDER BY dd.year, dd.quarter;


-- ─── Using Summary Tables (pre-aggregated) ──────────────────
-- Fast query from summary table instead of joining fact + dimensions
SELECT year, month, category, total_revenue, order_count
FROM summary_monthly_category
WHERE year = 2010
ORDER BY month, total_revenue DESC;

SELECT year, quarter, country, total_revenue, customer_count
FROM summary_quarterly_country
WHERE year = 2010
ORDER BY quarter, total_revenue DESC;
