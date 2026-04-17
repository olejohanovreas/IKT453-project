"""Comparison page: run same query against all 3 backends, show side-by-side."""

from dash import html, dcc
import dash_bootstrap_components as dbc


def create_layout():
    return dbc.Container([
        dbc.Row([
            dbc.Col(html.H2("Backend Comparison"), width=8),
            dbc.Col(
                dbc.Select(
                    id="compare-query-select",
                    options=[
                        {"label": "Revenue by Category (Year)", "value": "cat_year"},
                        {"label": "Top 10 Customers", "value": "top_customers"},
                        {"label": "Geographic Distribution", "value": "geo"},
                        {"label": "Monthly Sales Trend", "value": "trend"},
                        {"label": "Seasonal Comparison (Q1 vs Q4)", "value": "seasonal"},
                    ],
                    value="trend",
                ),
                width=4
            ),
        ], className="mb-3 align-items-center"),

        # Three charts side by side
        dbc.Row([
            dbc.Col([
                html.H5("MySQL", className="text-center"),
                dcc.Graph(id="compare-mysql-chart"),
            ], md=4),
            dbc.Col([
                html.H5("MongoDB", className="text-center"),
                dcc.Graph(id="compare-mongo-chart"),
            ], md=4),
            dbc.Col([
                html.H5("Cassandra", className="text-center"),
                dcc.Graph(id="compare-cass-chart"),
            ], md=4),
        ]),

        # Execution time comparison
        dbc.Row([
            dbc.Col([
                html.H5("Query Execution Time", className="mt-3"),
                dcc.Graph(id="compare-timing-chart"),
            ], md=12),
        ]),
    ], fluid=True, className="py-3")
