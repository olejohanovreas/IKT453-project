"""MongoDB explorer page layout."""

from dash import html, dcc
import dash_bootstrap_components as dbc


def create_layout():
    return dbc.Container([
        dbc.Row([
            dbc.Col(html.H2("MongoDB Data Warehouse"), width=8),
            dbc.Col(
                dbc.Select(
                    id="mongo-query-select",
                    options=[
                        {"label": "Revenue by Category (Year)", "value": "cat_year"},
                        {"label": "Revenue by Category (Month)", "value": "cat_month"},
                        {"label": "Top 10 Customers", "value": "top_customers"},
                        {"label": "Geographic Distribution", "value": "geo"},
                        {"label": "Monthly Sales Trend", "value": "trend"},
                        {"label": "Seasonal Comparison (Q1 vs Q4)", "value": "seasonal"},
                    ],
                    value="cat_year",
                ),
                width=4
            ),
        ], className="mb-3 align-items-center"),

        dbc.Row([
            dbc.Col(
                dbc.Select(
                    id="mongo-year-filter",
                    options=[
                        {"label": "2009", "value": "2009"},
                        {"label": "2010", "value": "2010"},
                        {"label": "2011", "value": "2011"},
                    ],
                    value="2010",
                    className="d-none",
                ),
                width=2, id="mongo-year-filter-col", className="d-none"
            ),
        ], className="mb-3"),

        dbc.Row([
            dbc.Col(dcc.Graph(id="mongo-chart"), md=12),
        ]),

        dbc.Row([
            dbc.Col([
                html.H5("Query Results"),
                html.Div(id="mongo-table")
            ], md=12),
        ], className="mt-3"),
    ], fluid=True, className="py-3")
