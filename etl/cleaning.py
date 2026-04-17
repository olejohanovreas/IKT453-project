"""
Data cleaning and transformation for Online Retail II dataset.

Reads raw CSV, cleans data, generates dimension tables and surrogate keys,
outputs cleaned files to data/cleaned/.
"""

import os
import sys
import pandas as pd
import numpy as np
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config


# Country-to-region mapping
COUNTRY_REGION_MAP = {
    'United Kingdom': 'Europe', 'France': 'Europe', 'Germany': 'Europe',
    'Spain': 'Europe', 'Italy': 'Europe', 'Belgium': 'Europe',
    'Netherlands': 'Europe', 'Switzerland': 'Europe', 'Portugal': 'Europe',
    'Norway': 'Europe', 'Sweden': 'Europe', 'Denmark': 'Europe',
    'Finland': 'Europe', 'Austria': 'Europe', 'Ireland': 'Europe',
    'Poland': 'Europe', 'Greece': 'Europe', 'Czech Republic': 'Europe',
    'Iceland': 'Europe', 'Lithuania': 'Europe', 'Malta': 'Europe',
    'Cyprus': 'Europe', 'Channel Islands': 'Europe', 'EIRE': 'Europe',
    'European Community': 'Europe', 'RSA': 'Africa',
    'USA': 'North America', 'Canada': 'North America',
    'Brazil': 'South America',
    'Japan': 'Asia', 'Singapore': 'Asia', 'Hong Kong': 'Asia',
    'Israel': 'Middle East', 'United Arab Emirates': 'Middle East',
    'Lebanon': 'Middle East', 'Bahrain': 'Middle East',
    'Saudi Arabia': 'Middle East',
    'Australia': 'Oceania',
    'Unspecified': 'Unknown',
}

# Simple product categorization based on description keywords
CATEGORY_KEYWORDS = {
    'Home Decor': ['candle', 'holder', 'light', 'lantern', 'frame', 'mirror', 'clock',
                   'vase', 'ornament', 'decoration', 'garland', 'wreath'],
    'Kitchen': ['mug', 'cup', 'plate', 'bowl', 'napkin', 'coaster', 'tray',
                'teapot', 'cake', 'spoon', 'fork', 'kitchen'],
    'Bags & Storage': ['bag', 'box', 'basket', 'tin', 'jar', 'container', 'storage'],
    'Stationery': ['card', 'notebook', 'pen', 'pencil', 'paper', 'stamp', 'letter',
                   'diary', 'calendar'],
    'Toys & Games': ['toy', 'game', 'doll', 'puzzle', 'craft', 'paint', 'bead'],
    'Garden': ['garden', 'plant', 'flower', 'seed', 'pot', 'watering'],
    'Gifts': ['gift', 'present', 'christmas', 'easter', 'birthday', 'wedding',
              'heart', 'love', 'vintage', 'retro'],
    'Textiles': ['towel', 'cushion', 'rug', 'blanket', 'curtain', 'fabric',
                 'ribbon', 'lace'],
}


def categorize_product(description):
    """Assign a product category based on description keywords."""
    if not isinstance(description, str):
        return 'Other'
    desc_lower = description.lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(kw in desc_lower for kw in keywords):
            return category
    return 'Other'


def generate_date_dimension(start_year=2009, end_year=2012):
    """Generate a complete date dimension table."""
    dates = pd.date_range(
        start=f'{start_year}-01-01',
        end=f'{end_year}-12-31',
        freq='D'
    )
    dim_date = pd.DataFrame({
        'date_key': dates.strftime('%Y%m%d').astype(int),
        'full_date': dates.date,
        'day_of_week': dates.day_name(),
        'day_of_month': dates.day,
        'month': dates.month,
        'month_name': dates.month_name(),
        'quarter': dates.quarter,
        'year': dates.year,
        'is_weekend': dates.weekday >= 5,
    })
    return dim_date


def clean_raw_data(input_path):
    """
    Clean the Online Retail II dataset.
    Returns cleaned DataFrame with derived fields.
    """
    print(f"Reading raw data from {input_path}...")

    # Try reading as Excel first (Online Retail II is .xlsx), fall back to CSV
    if input_path.endswith('.xlsx'):
        df = pd.read_excel(input_path)
    else:
        df = pd.read_csv(input_path, encoding='unicode_escape')

    print(f"  Raw records: {len(df)}")

    # Standardize column names
    df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')

    # Rename columns to match expected schema
    rename_map = {}
    if 'invoice' in df.columns:
        rename_map['invoice'] = 'invoice_no'
    if 'invoiceno' in df.columns:
        rename_map['invoiceno'] = 'invoice_no'
    if 'stockcode' in df.columns:
        rename_map['stockcode'] = 'stock_code'
    if 'stock_code' not in df.columns and 'stockcode' not in df.columns:
        for col in df.columns:
            if 'stock' in col:
                rename_map[col] = 'stock_code'
    if 'invoicedate' in df.columns:
        rename_map['invoicedate'] = 'invoice_date'
    if 'unitprice' in df.columns:
        rename_map['unitprice'] = 'unit_price'
    if 'price' in df.columns and 'unit_price' not in df.columns:
        rename_map['price'] = 'unit_price'
    if 'customerid' in df.columns:
        rename_map['customerid'] = 'customer_id'
    if 'customer_id' not in df.columns and 'customerid' not in df.columns:
        for col in df.columns:
            if 'customer' in col and 'id' in col.lower():
                rename_map[col] = 'customer_id'
    df.rename(columns=rename_map, inplace=True)

    # Drop rows missing critical fields
    df.dropna(subset=['invoice_no', 'stock_code', 'customer_id', 'quantity', 'unit_price'], inplace=True)
    print(f"  After dropping nulls: {len(df)}")

    # Remove cancellations (invoices starting with 'C')
    df['invoice_no'] = df['invoice_no'].astype(str)
    df = df[~df['invoice_no'].str.startswith('C')]
    print(f"  After removing cancellations: {len(df)}")

    # Remove rows with non-positive quantity or price
    df = df[(df['quantity'] > 0) & (df['unit_price'] > 0)]
    print(f"  After removing non-positive qty/price: {len(df)}")

    # Parse dates
    df['invoice_date'] = pd.to_datetime(df['invoice_date'])
    df['date_key'] = df['invoice_date'].dt.strftime('%Y%m%d').astype(int)

    # Calculate total amount
    df['total_amount'] = (df['quantity'] * df['unit_price']).round(2)

    # Clean text fields
    df['stock_code'] = df['stock_code'].astype(str).str.strip().str.upper()
    if 'description' in df.columns:
        df['description'] = df['description'].astype(str).str.strip()
    else:
        df['description'] = 'Unknown'
    df['country'] = df['country'].astype(str).str.strip()
    df['customer_id'] = df['customer_id'].astype(int).astype(str)

    # Derive category
    df['category'] = df['description'].apply(categorize_product)

    # Derive region
    df['region'] = df['country'].map(COUNTRY_REGION_MAP).fillna('Other')

    # Cast quantity to int
    df['quantity'] = df['quantity'].astype(int)

    print(f"  Final cleaned records: {len(df)}")
    return df


def build_dimensions(df):
    """Extract dimension tables from cleaned data."""
    # Product dimension
    dim_product = df[['stock_code', 'description', 'category']].drop_duplicates(subset='stock_code')
    dim_product = dim_product.reset_index(drop=True)
    dim_product.index += 1  # surrogate keys start at 1
    dim_product.index.name = 'product_key'
    dim_product = dim_product.reset_index()

    # Customer dimension
    dim_customer = df[['customer_id', 'country', 'region']].drop_duplicates(subset='customer_id')
    dim_customer = dim_customer.reset_index(drop=True)
    dim_customer.index += 1
    dim_customer.index.name = 'customer_key'
    dim_customer = dim_customer.reset_index()

    # Date dimension
    dim_date = generate_date_dimension()

    return dim_product, dim_customer, dim_date


def build_fact_table(df, dim_product, dim_customer):
    """Build fact_sales by joining with dimension surrogate keys."""
    # Create lookup maps
    product_map = dim_product.set_index('stock_code')['product_key'].to_dict()
    customer_map = dim_customer.set_index('customer_id')['customer_key'].to_dict()

    fact = df[['invoice_no', 'stock_code', 'customer_id', 'date_key',
               'quantity', 'unit_price', 'total_amount']].copy()
    fact.rename(columns={'invoice_no': 'order_id'}, inplace=True)

    fact['product_key'] = fact['stock_code'].map(product_map)
    fact['customer_key'] = fact['customer_id'].map(customer_map)

    # Drop rows where dimension lookup failed
    fact.dropna(subset=['product_key', 'customer_key'], inplace=True)
    fact['product_key'] = fact['product_key'].astype(int)
    fact['customer_key'] = fact['customer_key'].astype(int)

    # Select final columns
    fact = fact[['order_id', 'product_key', 'customer_key', 'date_key',
                 'quantity', 'unit_price', 'total_amount']]
    fact = fact.reset_index(drop=True)

    return fact


def save_outputs(dim_product, dim_customer, dim_date, fact, cleaned_df):
    """Save all cleaned data to CSV files."""
    os.makedirs(config.DATA_CLEANED_DIR, exist_ok=True)

    dim_product.to_csv(os.path.join(config.DATA_CLEANED_DIR, 'dim_product.csv'), index=False)
    dim_customer.to_csv(os.path.join(config.DATA_CLEANED_DIR, 'dim_customer.csv'), index=False)
    dim_date.to_csv(os.path.join(config.DATA_CLEANED_DIR, 'dim_date.csv'), index=False)
    fact.to_csv(os.path.join(config.DATA_CLEANED_DIR, 'fact_sales.csv'), index=False)

    # Also save the full cleaned denormalized data (used by Kafka producer)
    cleaned_df.to_csv(os.path.join(config.DATA_CLEANED_DIR, 'cleaned_sales.csv'), index=False)

    print(f"\nSaved to {config.DATA_CLEANED_DIR}/:")
    print(f"  dim_product.csv:    {len(dim_product)} rows")
    print(f"  dim_customer.csv:   {len(dim_customer)} rows")
    print(f"  dim_date.csv:       {len(dim_date)} rows")
    print(f"  fact_sales.csv:     {len(fact)} rows")
    print(f"  cleaned_sales.csv:  {len(cleaned_df)} rows")


def create_sample(cleaned_df, sample_size=1000):
    """Create a small sample for testing."""
    os.makedirs(config.DATA_SAMPLE_DIR, exist_ok=True)
    sample = cleaned_df.sample(n=min(sample_size, len(cleaned_df)), random_state=42)
    sample.to_csv(os.path.join(config.DATA_SAMPLE_DIR, 'sample_sales.csv'), index=False)
    print(f"  sample_sales.csv:   {len(sample)} rows")


if __name__ == '__main__':
    # Look for the raw data file
    raw_files = []
    if os.path.exists(config.DATA_RAW_DIR):
        raw_files = [f for f in os.listdir(config.DATA_RAW_DIR)
                     if f.endswith(('.csv', '.xlsx'))]

    if not raw_files:
        print("No raw data files found in data/raw/")
        print("Please download the 'Online Retail II' dataset from Kaggle")
        print("and place the .xlsx or .csv file in the data/raw/ directory.")
        sys.exit(1)

    input_path = os.path.join(config.DATA_RAW_DIR, raw_files[0])
    print(f"Using: {input_path}")

    # Clean
    cleaned_df = clean_raw_data(input_path)

    # Build dimensions
    dim_product, dim_customer, dim_date = build_dimensions(cleaned_df)

    # Build fact table
    fact = build_fact_table(cleaned_df, dim_product, dim_customer)

    # Save
    save_outputs(dim_product, dim_customer, dim_date, fact, cleaned_df)
    create_sample(cleaned_df)

    print("\nCleaning complete!")
