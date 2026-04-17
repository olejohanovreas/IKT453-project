"""Callbacks for the MySQL explorer page."""

from dash import Output, Input, State, callback, dash_table, html, no_update
import plotly.express as px
import plotly.graph_objects as go

from frontend.db import mysql_client


@callback(
    Output("mysql-year-filter-col", "className"),
    Input("mysql-query-select", "value"),
)
def toggle_year_filter(query):
    if query == "cat_month":
        return ""
    return "d-none"


@callback(
    Output("mysql-chart", "figure"),
    Output("mysql-table", "children"),
    Input("mysql-query-select", "value"),
    Input("mysql-year-filter", "value"),
)
def update_mysql_view(query, year):
    try:
        if query == "cat_year":
            df = mysql_client.revenue_by_category_year()
            fig = px.bar(df, x='year', y='total_revenue', color='category',
                         title='Revenue by Category per Year', barmode='group')
        elif query == "cat_month":
            df = mysql_client.revenue_by_category_month(year)
            fig = px.bar(df, x='month', y='total_revenue', color='category',
                         title=f'Revenue by Category per Month ({year})', barmode='stack')
        elif query == "top_customers":
            df = mysql_client.top_customers()
            fig = px.bar(df, x='customer_id', y='total_spend', color='country',
                         title='Top 10 Customers by Total Spend')
        elif query == "geo":
            df = mysql_client.geographic_distribution()
            fig = px.bar(df.head(15), x='country', y='total_revenue',
                         title='Sales by Country (Top 15)', color='region')
        elif query == "trend":
            df = mysql_client.monthly_sales_trend()
            df['period'] = df['year'].astype(str) + '-' + df['month'].astype(str).str.zfill(2)
            fig = px.line(df, x='period', y='monthly_revenue',
                          title='Monthly Sales Trend')
        elif query == "seasonal":
            df = mysql_client.seasonal_comparison()
            df['label'] = 'Q' + df['quarter'].astype(str)
            fig = px.bar(df, x='year', y='quarterly_revenue', color='label',
                         title='Seasonal Comparison: Q1 vs Q4', barmode='group')
        else:
            return go.Figure(), html.P("Select a query")

        fig.update_layout(margin=dict(l=40, r=20, t=40, b=40))

        table = dash_table.DataTable(
            data=df.head(50).to_dict('records'),
            columns=[{"name": c, "id": c} for c in df.columns],
            style_table={'overflowX': 'auto'},
            style_cell={'textAlign': 'left', 'padding': '8px'},
            style_header={'fontWeight': 'bold'},
            page_size=15,
        )
        return fig, table

    except Exception as e:
        return go.Figure().update_layout(title=f"Error: {str(e)[:80]}"), html.P(f"Error: {e}")
