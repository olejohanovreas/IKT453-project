"""MongoDB client for frontend queries using aggregation pipelines."""

import pandas as pd
from pymongo import MongoClient
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'etl'))
import config


def get_db():
    client = MongoClient(
        host=config.MONGO_HOST,
        port=config.MONGO_PORT,
        username=config.MONGO_USER,
        password=config.MONGO_PASSWORD,
        authSource='admin'
    )
    return client, client[config.MONGO_DATABASE]


def revenue_by_category_year():
    """Query 1: Revenue by product category per year."""
    client, db = get_db()
    pipeline = [
        {"$group": {
            "_id": {"category": "$product.category", "year": "$date.year"},
            "total_revenue": {"$sum": "$total_amount"},
            "total_quantity": {"$sum": "$quantity"},
            "order_count": {"$addToSet": "$order_id"}
        }},
        {"$project": {
            "category": "$_id.category",
            "year": "$_id.year",
            "total_revenue": {"$round": ["$total_revenue", 2]},
            "total_quantity": 1,
            "order_count": {"$size": "$order_count"},
            "_id": 0
        }},
        {"$sort": {"year": 1, "total_revenue": -1}}
    ]
    result = list(db.sales.aggregate(pipeline))
    client.close()
    return pd.DataFrame(result)


def revenue_by_category_month(year):
    """Query 1 drill-down: Revenue by category per month."""
    client, db = get_db()
    pipeline = [
        {"$match": {"date.year": int(year)}},
        {"$group": {
            "_id": {"category": "$product.category", "month": "$date.month"},
            "total_revenue": {"$sum": "$total_amount"},
            "total_quantity": {"$sum": "$quantity"}
        }},
        {"$project": {
            "category": "$_id.category",
            "month": "$_id.month",
            "total_revenue": {"$round": ["$total_revenue", 2]},
            "total_quantity": 1,
            "_id": 0
        }},
        {"$sort": {"month": 1, "total_revenue": -1}}
    ]
    result = list(db.sales.aggregate(pipeline))
    client.close()
    return pd.DataFrame(result)


def top_customers(limit=10):
    """Query 2: Top customers by total spend."""
    client, db = get_db()
    pipeline = [
        {"$group": {
            "_id": {
                "customer_id": "$customer.customer_id",
                "country": "$customer.country",
                "region": "$customer.region"
            },
            "total_spend": {"$sum": "$total_amount"},
            "order_count": {"$addToSet": "$order_id"}
        }},
        {"$project": {
            "customer_id": "$_id.customer_id",
            "country": "$_id.country",
            "region": "$_id.region",
            "total_spend": {"$round": ["$total_spend", 2]},
            "order_count": {"$size": "$order_count"},
            "_id": 0
        }},
        {"$sort": {"total_spend": -1}},
        {"$limit": int(limit)}
    ]
    result = list(db.sales.aggregate(pipeline))
    client.close()
    return pd.DataFrame(result)


def geographic_distribution():
    """Query 3: Sales by country."""
    client, db = get_db()
    pipeline = [
        {"$group": {
            "_id": {"country": "$customer.country", "region": "$customer.region"},
            "total_revenue": {"$sum": "$total_amount"},
            "customer_count": {"$addToSet": "$customer.customer_id"},
            "order_count": {"$addToSet": "$order_id"}
        }},
        {"$project": {
            "country": "$_id.country",
            "region": "$_id.region",
            "total_revenue": {"$round": ["$total_revenue", 2]},
            "customer_count": {"$size": "$customer_count"},
            "order_count": {"$size": "$order_count"},
            "_id": 0
        }},
        {"$sort": {"total_revenue": -1}}
    ]
    result = list(db.sales.aggregate(pipeline))
    client.close()
    return pd.DataFrame(result)


def monthly_sales_trend():
    """Query 4: Monthly sales trend."""
    client, db = get_db()
    pipeline = [
        {"$group": {
            "_id": {"year": "$date.year", "month": "$date.month"},
            "monthly_revenue": {"$sum": "$total_amount"},
            "monthly_orders": {"$addToSet": "$order_id"},
            "monthly_quantity": {"$sum": "$quantity"}
        }},
        {"$project": {
            "year": "$_id.year",
            "month": "$_id.month",
            "monthly_revenue": {"$round": ["$monthly_revenue", 2]},
            "monthly_orders": {"$size": "$monthly_orders"},
            "monthly_quantity": 1,
            "_id": 0
        }},
        {"$sort": {"year": 1, "month": 1}}
    ]
    result = list(db.sales.aggregate(pipeline))
    client.close()
    return pd.DataFrame(result)


def seasonal_comparison():
    """Query 5: Q4 vs Q1 comparison."""
    client, db = get_db()
    pipeline = [
        {"$match": {"date.quarter": {"$in": [1, 4]}}},
        {"$group": {
            "_id": {"year": "$date.year", "quarter": "$date.quarter"},
            "quarterly_revenue": {"$sum": "$total_amount"},
            "quarterly_orders": {"$addToSet": "$order_id"}
        }},
        {"$project": {
            "year": "$_id.year",
            "quarter": "$_id.quarter",
            "quarterly_revenue": {"$round": ["$quarterly_revenue", 2]},
            "quarterly_orders": {"$size": "$quarterly_orders"},
            "_id": 0
        }},
        {"$sort": {"year": 1, "quarter": 1}}
    ]
    result = list(db.sales.aggregate(pipeline))
    client.close()
    return pd.DataFrame(result)


def get_overview_stats():
    """Get high-level overview statistics."""
    client, db = get_db()
    pipeline = [
        {"$group": {
            "_id": None,
            "total_rows": {"$sum": 1},
            "total_orders": {"$addToSet": "$order_id"},
            "total_revenue": {"$sum": "$total_amount"},
            "avg_item_value": {"$avg": "$total_amount"}
        }},
        {"$project": {
            "total_rows": 1,
            "total_orders": {"$size": "$total_orders"},
            "total_revenue": {"$round": ["$total_revenue", 2]},
            "avg_item_value": {"$round": ["$avg_item_value", 2]},
            "_id": 0
        }}
    ]
    result = list(db.sales.aggregate(pipeline))
    client.close()
    return pd.DataFrame(result) if result else pd.DataFrame()
