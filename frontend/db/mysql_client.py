"""MySQL client for frontend queries."""

import mysql.connector
import pandas as pd
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'etl'))
import config


def get_connection():
    return mysql.connector.connect(
        host=config.MYSQL_HOST,
        port=config.MYSQL_PORT,
        database=config.MYSQL_DATABASE,
        user=config.MYSQL_USER,
        password=config.MYSQL_PASSWORD
    )


def query_df(sql, params=None):
    """Execute SQL and return a pandas DataFrame."""
    conn = get_connection()
    df = pd.read_sql(sql, conn, params=params)
    conn.close()
    return df


def revenue_by_category_year():
    """Query 1: Revenue by product category per year."""
    return query_df("""
        SELECT dp.category, dd.year,
               SUM(fs.total_amount) AS total_revenue,
               SUM(fs.quantity) AS total_quantity,
               COUNT(DISTINCT fs.order_id) AS order_count
        FROM fact_sales fs
        JOIN dim_product dp ON fs.product_key = dp.product_key
        JOIN dim_date dd ON fs.date_key = dd.date_key
        GROUP BY dp.category, dd.year
        ORDER BY dd.year, total_revenue DESC
    """)


def revenue_by_category_month(year):
    """Query 1 drill-down: Revenue by category per month for a given year."""
    return query_df("""
        SELECT dp.category, dd.month, dd.month_name,
               SUM(fs.total_amount) AS total_revenue,
               SUM(fs.quantity) AS total_quantity
        FROM fact_sales fs
        JOIN dim_product dp ON fs.product_key = dp.product_key
        JOIN dim_date dd ON fs.date_key = dd.date_key
        WHERE dd.year = %s
        GROUP BY dp.category, dd.month, dd.month_name
        ORDER BY dd.month, total_revenue DESC
    """, params=(year,))


def top_customers(limit=10):
    """Query 2: Top customers by total spend."""
    return query_df(f"""
        SELECT dc.customer_id, dc.country, dc.region,
               SUM(fs.total_amount) AS total_spend,
               COUNT(DISTINCT fs.order_id) AS order_count
        FROM fact_sales fs
        JOIN dim_customer dc ON fs.customer_key = dc.customer_key
        GROUP BY dc.customer_id, dc.country, dc.region
        ORDER BY total_spend DESC
        LIMIT {int(limit)}
    """)


def geographic_distribution():
    """Query 3: Sales by country."""
    return query_df("""
        SELECT dc.country, dc.region,
               SUM(fs.total_amount) AS total_revenue,
               COUNT(DISTINCT dc.customer_id) AS customer_count,
               COUNT(DISTINCT fs.order_id) AS order_count
        FROM fact_sales fs
        JOIN dim_customer dc ON fs.customer_key = dc.customer_key
        GROUP BY dc.country, dc.region
        ORDER BY total_revenue DESC
    """)


def monthly_sales_trend():
    """Query 4: Monthly sales trend."""
    return query_df("""
        SELECT dd.year, dd.month, dd.month_name,
               SUM(fs.total_amount) AS monthly_revenue,
               COUNT(DISTINCT fs.order_id) AS monthly_orders,
               SUM(fs.quantity) AS monthly_quantity
        FROM fact_sales fs
        JOIN dim_date dd ON fs.date_key = dd.date_key
        GROUP BY dd.year, dd.month, dd.month_name
        ORDER BY dd.year, dd.month
    """)


def seasonal_comparison():
    """Query 5: Q4 vs Q1 comparison."""
    return query_df("""
        SELECT dd.year, dd.quarter,
               SUM(fs.total_amount) AS quarterly_revenue,
               COUNT(DISTINCT fs.order_id) AS quarterly_orders
        FROM fact_sales fs
        JOIN dim_date dd ON fs.date_key = dd.date_key
        WHERE dd.quarter IN (1, 4)
        GROUP BY dd.year, dd.quarter
        ORDER BY dd.year, dd.quarter
    """)


def summary_monthly_category():
    """Read from pre-aggregated summary table."""
    return query_df("SELECT * FROM summary_monthly_category ORDER BY year, month, category")


def get_overview_stats():
    """Get high-level overview statistics."""
    return query_df("""
        SELECT
            COUNT(*) AS total_rows,
            COUNT(DISTINCT order_id) AS total_orders,
            SUM(total_amount) AS total_revenue,
            AVG(total_amount) AS avg_item_value,
            MIN(date_key) AS min_date,
            MAX(date_key) AS max_date
        FROM fact_sales
    """)
