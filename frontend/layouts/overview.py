"""Overview/landing page layout."""

from dash import html, dcc
import dash_bootstrap_components as dbc


def create_layout():
    return dbc.Container([
        dbc.Row([
            dbc.Col(html.H2("Data Warehouse Overview"), width=12)
        ], className="mb-4"),

        # Stats cards row
        dbc.Row([
            dbc.Col(dbc.Card([
                dbc.CardBody([
                    html.H6("Total Revenue", className="card-subtitle text-muted"),
                    html.H3(id="overview-revenue", children="Loading..."),
                ])
            ], color="primary", outline=True), md=3),
            dbc.Col(dbc.Card([
                dbc.CardBody([
                    html.H6("Total Orders", className="card-subtitle text-muted"),
                    html.H3(id="overview-orders", children="Loading..."),
                ])
            ], color="success", outline=True), md=3),
            dbc.Col(dbc.Card([
                dbc.CardBody([
                    html.H6("Total Line Items", className="card-subtitle text-muted"),
                    html.H3(id="overview-rows", children="Loading..."),
                ])
            ], color="info", outline=True), md=3),
            dbc.Col(dbc.Card([
                dbc.CardBody([
                    html.H6("Avg Item Value", className="card-subtitle text-muted"),
                    html.H3(id="overview-avg", children="Loading..."),
                ])
            ], color="warning", outline=True), md=3),
        ], className="mb-4"),

        # Charts
        dbc.Row([
            dbc.Col(dcc.Graph(id="overview-trend-chart"), md=8),
            dbc.Col(dcc.Graph(id="overview-category-chart"), md=4),
        ]),
    ], fluid=True, className="py-3")
