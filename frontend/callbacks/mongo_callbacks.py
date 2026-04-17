"""Callbacks for the MongoDB explorer page."""

from dash import Output, Input, callback, dash_table, html
import plotly.express as px
import plotly.graph_objects as go

from frontend.db import mongo_client


@callback(
    Output("mongo-year-filter-col", "className"),
    Input("mongo-query-select", "value"),
)
def toggle_year_filter(query):
    if query == "cat_month":
        return ""
    return "d-none"


@callback(
    Output("mongo-chart", "figure"),
    Output("mongo-table", "children"),
    Input("mongo-query-select", "value"),
    Input("mongo-year-filter", "value"),
)
def update_mongo_view(query, year):
    try:
        if query == "cat_year":
            df = mongo_client.revenue_by_category_year()
            fig = px.bar(df, x='year', y='total_revenue', color='category',
                         title='Revenue by Category per Year', barmode='group')
        elif query == "cat_month":
            df = mongo_client.revenue_by_category_month(year)
            fig = px.bar(df, x='month', y='total_revenue', color='category',
                         title=f'Revenue by Category per Month ({year})', barmode='stack')
        elif query == "top_customers":
            df = mongo_client.top_customers()
            fig = px.bar(df, x='customer_id', y='total_spend', color='country',
                         title='Top 10 Customers by Total Spend')
        elif query == "geo":
            df = mongo_client.geographic_distribution()
            fig = px.bar(df.head(15), x='country', y='total_revenue',
                         title='Sales by Country (Top 15)')
        elif query == "trend":
            df = mongo_client.monthly_sales_trend()
            df['period'] = df['year'].astype(str) + '-' + df['month'].astype(str).str.zfill(2)
            fig = px.line(df, x='period', y='monthly_revenue',
                          title='Monthly Sales Trend')
        elif query == "seasonal":
            df = mongo_client.seasonal_comparison()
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
