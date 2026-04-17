"""Callbacks for the comparison page — runs same query against all 3 backends."""

import time
from dash import Output, Input, callback, html
import plotly.express as px
import plotly.graph_objects as go

from frontend.db import mysql_client, mongo_client, cassandra_client


def run_query(client, query_name):
    """Run a query and return (dataframe, execution_time_ms)."""
    start = time.time()
    if query_name == "cat_year":
        df = client.revenue_by_category_year()
    elif query_name == "top_customers":
        df = client.top_customers()
    elif query_name == "geo":
        df = client.geographic_distribution()
    elif query_name == "trend":
        df = client.monthly_sales_trend()
    elif query_name == "seasonal":
        df = client.seasonal_comparison()
    else:
        df = client.revenue_by_category_year()
    elapsed = (time.time() - start) * 1000
    return df, elapsed


def make_chart(df, query_name, title_prefix):
    """Create a chart based on query type."""
    if df.empty:
        return go.Figure().update_layout(title=f"{title_prefix}: No data")

    try:
        if query_name == "cat_year":
            fig = px.bar(df, x='year', y='total_revenue', color='category',
                         title=f'{title_prefix}', barmode='group')
        elif query_name == "top_customers":
            fig = px.bar(df, x='customer_id', y='total_spend',
                         title=f'{title_prefix}')
        elif query_name == "geo":
            fig = px.bar(df.head(10), x='country', y='total_revenue',
                         title=f'{title_prefix}')
        elif query_name == "trend":
            df['period'] = df['year'].astype(str) + '-' + df['month'].astype(str).str.zfill(2)
            fig = px.line(df, x='period', y='monthly_revenue',
                          title=f'{title_prefix}')
        elif query_name == "seasonal":
            df['label'] = 'Q' + df['quarter'].astype(str)
            fig = px.bar(df, x='year', y='quarterly_revenue', color='label',
                         title=f'{title_prefix}', barmode='group')
        else:
            fig = go.Figure()

        fig.update_layout(
            margin=dict(l=30, r=10, t=40, b=30),
            showlegend=False,
            height=350,
        )
        return fig
    except Exception as e:
        return go.Figure().update_layout(title=f"Error: {str(e)[:50]}")


@callback(
    Output("compare-mysql-chart", "figure"),
    Output("compare-mongo-chart", "figure"),
    Output("compare-cass-chart", "figure"),
    Output("compare-timing-chart", "figure"),
    Input("compare-query-select", "value"),
)
def update_comparison(query):
    timings = {}

    # MySQL
    try:
        mysql_df, mysql_time = run_query(mysql_client, query)
        mysql_fig = make_chart(mysql_df, query, "MySQL")
        timings['MySQL'] = mysql_time
    except Exception as e:
        mysql_fig = go.Figure().update_layout(title=f"MySQL Error: {str(e)[:50]}")
        timings['MySQL'] = 0

    # MongoDB
    try:
        mongo_df, mongo_time = run_query(mongo_client, query)
        mongo_fig = make_chart(mongo_df, query, "MongoDB")
        timings['MongoDB'] = mongo_time
    except Exception as e:
        mongo_fig = go.Figure().update_layout(title=f"MongoDB Error: {str(e)[:50]}")
        timings['MongoDB'] = 0

    # Cassandra
    try:
        cass_df, cass_time = run_query(cassandra_client, query)
        cass_fig = make_chart(cass_df, query, "Cassandra")
        timings['Cassandra'] = cass_time
    except Exception as e:
        cass_fig = go.Figure().update_layout(title=f"Cassandra Error: {str(e)[:50]}")
        timings['Cassandra'] = 0

    # Timing comparison bar chart
    timing_fig = px.bar(
        x=list(timings.keys()),
        y=list(timings.values()),
        labels={'x': 'Database', 'y': 'Execution Time (ms)'},
        title='Query Execution Time Comparison',
        color=list(timings.keys()),
    )
    timing_fig.update_layout(
        showlegend=False,
        margin=dict(l=40, r=20, t=40, b=40),
        height=300,
    )

    return mysql_fig, mongo_fig, cass_fig, timing_fig
