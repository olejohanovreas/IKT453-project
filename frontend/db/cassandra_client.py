"""Cassandra client for frontend queries."""

import pandas as pd
from cassandra.cluster import Cluster
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'etl'))
import config


def get_session():
    cluster = Cluster([config.CASSANDRA_HOST], port=config.CASSANDRA_PORT)
    session = cluster.connect(config.CASSANDRA_KEYSPACE)
    return cluster, session


def query_df(cql, params=None):
    """Execute CQL and return a pandas DataFrame."""
    cluster, session = get_session()
    if params:
        prepared = session.prepare(cql)
        rows = session.execute(prepared, params)
    else:
        rows = session.execute(cql)
    df = pd.DataFrame(list(rows))
    session.shutdown()
    cluster.shutdown()
    return df


def revenue_by_category_year():
    """Query 1: Revenue by category per year (from summary table)."""
    df = query_df("""
        SELECT year, month, category, total_revenue, total_quantity, order_count
        FROM summary_monthly_category
    """)
    if df.empty:
        return df
    # Aggregate months to year level
    df['total_revenue'] = df['total_revenue'].astype(float)
    df['total_quantity'] = df['total_quantity'].astype(int)
    df['order_count'] = df['order_count'].astype(int)
    result = df.groupby(['category', 'year']).agg({
        'total_revenue': 'sum',
        'total_quantity': 'sum',
        'order_count': 'sum'
    }).reset_index()
    result = result.sort_values(['year', 'total_revenue'], ascending=[True, False])
    return result


def revenue_by_category_month(year):
    """Query 1 drill-down: Revenue by category per month."""
    df = query_df(
        "SELECT month, category, total_revenue, total_quantity FROM summary_monthly_category WHERE year = ?",
        (int(year),)
    )
    if df.empty:
        return df
    df['total_revenue'] = df['total_revenue'].astype(float)
    df['total_quantity'] = df['total_quantity'].astype(int)
    return df.sort_values(['month', 'total_revenue'], ascending=[True, False])


def top_customers(limit=10):
    """Query 2: Top customers — computed from sales_by_country table."""
    # Cassandra doesn't support ORDER BY on non-clustering columns easily,
    # so we pull data and sort in Python
    df = query_df("SELECT customer_id, country, quantity, total_amount FROM sales_by_country")
    if df.empty:
        return df
    df['total_amount'] = df['total_amount'].astype(float)
    result = df.groupby(['customer_id', 'country']).agg({
        'total_amount': 'sum',
    }).reset_index()
    result.columns = ['customer_id', 'country', 'total_spend']
    result = result.sort_values('total_spend', ascending=False).head(int(limit))
    return result


def geographic_distribution():
    """Query 3: Sales by country."""
    df = query_df("""
        SELECT country, year, quarter, total_amount, customer_id
        FROM sales_by_country
    """)
    if df.empty:
        return df
    df['total_amount'] = df['total_amount'].astype(float)
    result = df.groupby('country').agg(
        total_revenue=('total_amount', 'sum'),
        customer_count=('customer_id', 'nunique')
    ).reset_index()
    result = result.sort_values('total_revenue', ascending=False)
    return result


def monthly_sales_trend():
    """Query 4: Monthly sales trend from summary table."""
    df = query_df("""
        SELECT year, month, total_revenue, total_quantity, order_count
        FROM summary_monthly_category
    """)
    if df.empty:
        return df
    df['total_revenue'] = df['total_revenue'].astype(float)
    df['total_quantity'] = df['total_quantity'].astype(int)
    df['order_count'] = df['order_count'].astype(int)
    result = df.groupby(['year', 'month']).agg({
        'total_revenue': 'sum',
        'total_quantity': 'sum',
        'order_count': 'sum'
    }).reset_index()
    result.columns = ['year', 'month', 'monthly_revenue', 'monthly_quantity', 'monthly_orders']
    return result.sort_values(['year', 'month'])


def seasonal_comparison():
    """Query 5: Q4 vs Q1 comparison from summary table."""
    df = query_df("""
        SELECT year, quarter, country, total_revenue
        FROM summary_quarterly_country
    """)
    if df.empty:
        return df
    df['total_revenue'] = df['total_revenue'].astype(float)
    df = df[df['quarter'].isin([1, 4])]
    result = df.groupby(['year', 'quarter']).agg(
        quarterly_revenue=('total_revenue', 'sum')
    ).reset_index()
    return result.sort_values(['year', 'quarter'])


def get_overview_stats():
    """Get high-level statistics from summary tables."""
    df = query_df("SELECT date_key, total_revenue, total_orders, total_quantity FROM summary_daily_sales")
    if df.empty:
        return pd.DataFrame([{
            'total_rows': 0, 'total_orders': 0,
            'total_revenue': 0, 'avg_item_value': 0
        }])
    return pd.DataFrame([{
        'total_rows': int(df['total_quantity'].sum()),
        'total_orders': int(df['total_orders'].sum()),
        'total_revenue': float(df['total_revenue'].sum()),
        'avg_item_value': round(float(df['total_revenue'].sum()) / max(int(df['total_quantity'].sum()), 1), 2)
    }])
