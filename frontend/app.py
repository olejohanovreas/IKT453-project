#!/usr/bin/env python3
"""
E-Commerce Data Warehouse Dashboard
Umbrella frontend accessing MySQL, MongoDB, and Cassandra backends.
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import dash
from dash import html, dcc
import dash_bootstrap_components as dbc

from frontend.layouts import overview, mysql_explorer, mongo_explorer, cassandra_explorer, comparison

# Import callbacks (registers them via decorators)
from frontend.callbacks import overview_callbacks
from frontend.callbacks import mysql_callbacks
from frontend.callbacks import mongo_callbacks
from frontend.callbacks import cassandra_callbacks
from frontend.callbacks import comparison_callbacks

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.FLATLY],
    suppress_callback_exceptions=True,
    assets_folder=os.path.join(os.path.dirname(__file__), 'assets'),
)

app.title = "E-Commerce Data Warehouse"

# Main layout with tabs
app.layout = dbc.Container([
    dbc.Row([
        dbc.Col(html.H1("E-Commerce Data Warehouse", className="text-primary"), width=12),
    ], className="py-2"),

    dbc.Tabs(id="tabs", active_tab="overview", children=[
        dbc.Tab(label="Overview", tab_id="overview"),
        dbc.Tab(label="MySQL", tab_id="mysql"),
        dbc.Tab(label="MongoDB", tab_id="mongodb"),
        dbc.Tab(label="Cassandra", tab_id="cassandra"),
        dbc.Tab(label="Comparison", tab_id="comparison"),
    ], className="mb-3"),

    html.Div(id="tab-content"),
], fluid=True)


@app.callback(
    dash.Output("tab-content", "children"),
    dash.Input("tabs", "active_tab"),
)
def render_tab(active_tab):
    if active_tab == "overview":
        return overview.create_layout()
    elif active_tab == "mysql":
        return mysql_explorer.create_layout()
    elif active_tab == "mongodb":
        return mongo_explorer.create_layout()
    elif active_tab == "cassandra":
        return cassandra_explorer.create_layout()
    elif active_tab == "comparison":
        return comparison.create_layout()
    return html.P("Select a tab")


if __name__ == '__main__':
    print("Starting E-Commerce Data Warehouse Dashboard...")
    print("Open http://localhost:8050 in your browser")
    app.run(debug=True, host='0.0.0.0', port=8050)
