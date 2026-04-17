// MongoDB initialization: collections, indexes, validation

db = db.getSiblingDB('ecommerce_dw');

// Main sales collection (denormalized embedded documents)
db.createCollection('sales');

// Indexes for common query patterns
db.sales.createIndex({ "date.year": 1, "date.month": 1 });
db.sales.createIndex({ "product.category": 1 });
db.sales.createIndex({ "customer.country": 1 });
db.sales.createIndex({ "order_id": 1 });
db.sales.createIndex({ "date.year": 1, "product.category": 1 });
db.sales.createIndex({ "customer.country": 1, "date.year": 1 });

// Summary collections (populated by batch jobs)
db.createCollection('summary_monthly_category');
db.summary_monthly_category.createIndex({ "year": 1, "month": 1, "category": 1 }, { unique: true });

db.createCollection('summary_quarterly_country');
db.summary_quarterly_country.createIndex({ "year": 1, "quarter": 1, "country": 1 }, { unique: true });

db.createCollection('summary_daily_sales');
db.summary_daily_sales.createIndex({ "date_key": 1 }, { unique: true });

// Dimension reference collections (for frontend dropdowns)
db.createCollection('products');
db.products.createIndex({ "stock_code": 1 }, { unique: true });

db.createCollection('customers');
db.customers.createIndex({ "customer_id": 1 }, { unique: true });

print('MongoDB ecommerce_dw initialized successfully');
