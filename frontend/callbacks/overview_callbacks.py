"""Callbacks for the overview page."""

from dash import Output, Input, callback
import plotly.express as px
import plotly.graph_objects as go

from frontend.db import mysql_client


@callback(
    Output("overview-revenue", "children"),
    Output("overview-orders", "children"),
    Output("overview-rows", "children"),
    Output("overview-avg", "children"),
    Input("tabs", "active_tab"),
)
def update_overview_stats(active_tab):
    try:
        stats = mysql_client.get_overview_stats()
        if stats.empty:
            return "N/A", "N/A", "N/A", "N/A"
        row = stats.iloc[0]
        revenue = f"${row['total_revenue']:,.2f}" if row['total_revenue'] else "N/A"
        orders = f"{int(row['total_orders']):,}" if row['total_orders'] else "N/A"
        rows = f"{int(row['total_rows']):,}" if row['total_rows'] else "N/A"
        avg = f"${row['avg_item_value']:.2f}" if row['avg_item_value'] else "N/A"
        return revenue, orders, rows, avg
    except Exception as e:
        return f"Error", f"Error", f"Error", str(e)[:30]


@callback(
    Output("overview-trend-chart", "figure"),
    Input("tabs", "active_tab"),
)
def update_overview_trend(active_tab):
    try:
        df = mysql_client.monthly_sales_trend()
        if df.empty:
            return go.Figure().update_layout(title="No data available")
        df['period'] = df['year'].astype(str) + '-' + df['month'].astype(str).str.zfill(2)
        fig = px.line(df, x='period', y='monthly_revenue',
                      title='Monthly Revenue Trend',
                      labels={'monthly_revenue': 'Revenue ($)', 'period': 'Month'})
        fig.update_layout(margin=dict(l=40, r=20, t=40, b=40))
        return fig
    except Exception:
        return go.Figure().update_layout(title="Error loading data")


@callback(
    Output("overview-category-chart", "figure"),
    Input("tabs", "active_tab"),
)
def update_overview_category(active_tab):
    try:
        df = mysql_client.revenue_by_category_year()
        if df.empty:
            return go.Figure().update_layout(title="No data available")
        cat_totals = df.groupby('category')['total_revenue'].sum().reset_index()
        cat_totals = cat_totals.sort_values('total_revenue', ascending=False).head(8)
        fig = px.pie(cat_totals, values='total_revenue', names='category',
                     title='Revenue by Category')
        fig.update_layout(margin=dict(l=20, r=20, t=40, b=20))
        return fig
    except Exception:
        return go.Figure().update_layout(title="Error loading data")
