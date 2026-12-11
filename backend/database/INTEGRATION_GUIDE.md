# Manufacturing ERP Integration Guide

## Overview
This guide explains how to integrate sales functionality with existing procurement data, creating a complete manufacturing ERP system.

## Architecture

### Product Hierarchy
```
Products Table:
├── Finished Products (product_type = 'Finished Product', finished_good_id = NULL)
│   ├── Laptop Pro 15"
│   ├── Backpack Standard
│   └── Smartphone Pro
└── Raw Materials (product_type = 'Raw Material', finished_good_id → Finished Product)
    ├── Steel Sheet → Laptop Pro 15"
    ├── Plastic Pellet → Laptop Pro 15"
    ├── Cotton Fabric → Backpack Standard
    └── Zipper → Backpack Standard
```

### Data Flow
```
PROCUREMENT (Inward)
Suppliers → Purchase Orders → Raw Materials (with finished_good_id)
                                    ↓
                              Finished Products
                                    ↓
SALES (Outward)
Customers → Sales Orders → Finished Products → Sales Invoices
```

## Setup Steps

### Step 1: Run Migration
Apply the schema changes to add sales tables and enhance existing tables:

```bash
cd backend/database
docker-compose exec -T postgres psql -U procurement_user -d procurement_db < migration_add_sales_tables.sql
```

Or if running locally:
```bash
psql -U procurement_user -d procurement_db -h localhost -p 5434 < migration_add_sales_tables.sql
```

### Step 2: Update Products
Classify existing products and create product hierarchy:

```bash
python3 update_products_for_manufacturing.py
```

This script:
- Classifies existing products as Raw Materials or Finished Products
- Creates 10 finished products (Laptops, Backpacks, Smartphones, Chairs, Lamps, Monitors)
- Links raw materials to finished products via `finished_good_id`
- Updates procurement records to link to finished products

### Step 3: Generate Sales Data
Generate customers, sales orders, and invoices:

```bash
python3 generate_sales_data.py
```

This creates:
- 10,000 customers
- 10,000 sales orders (5 years of data)
- 10,000 sales order items (only finished products)
- 10,000 sales invoices
- 10,000 sales invoice items

## Table Relationships

### Products Table
- `product_type`: 'Raw Material' or 'Finished Product'
- `finished_good_id`: For raw materials, links to finished product. NULL for finished products.

### Purchase Order Items
- `product_id`: Raw material being purchased
- `finished_good_id`: Which finished product this procurement supports

### Sales Order Items
- `product_id`: Must be a Finished Product (enforced by constraint)
- Links to sales order and customer

## Profit Margin Queries

### Example: Product Profitability
```sql
SELECT 
    fp.product_name as finished_product,
    SUM(soi.line_total) as total_revenue,
    SUM(poi.line_total) as procurement_cost,
    SUM(soi.line_total) - SUM(poi.line_total) as gross_profit,
    ((SUM(soi.line_total) - SUM(poi.line_total)) / SUM(soi.line_total)) * 100 as margin_percent
FROM products fp
LEFT JOIN sales_order_items soi ON fp.product_id = soi.product_id
LEFT JOIN products rm ON rm.finished_good_id = fp.product_id
LEFT JOIN purchase_order_items poi ON rm.product_id = poi.product_id 
    AND poi.finished_good_id = fp.product_id
WHERE fp.product_type = 'Finished Product'
GROUP BY fp.product_id, fp.product_name;
```

### Example: Customer Profitability
```sql
SELECT 
    c.company_name,
    SUM(si.total_amount) as total_revenue,
    SUM(poi.line_total) as total_cost,
    SUM(si.total_amount) - SUM(poi.line_total) as profit,
    ((SUM(si.total_amount) - SUM(poi.line_total)) / SUM(si.total_amount)) * 100 as margin_percent
FROM customers c
JOIN sales_invoices si ON c.customer_id = si.customer_id
JOIN sales_orders so ON si.so_id = so.so_id
JOIN sales_order_items soi ON so.so_id = soi.so_id
JOIN products p ON soi.product_id = p.product_id
LEFT JOIN products rm ON rm.finished_good_id = p.product_id
LEFT JOIN purchase_order_items poi ON rm.product_id = poi.product_id 
    AND poi.finished_good_id = p.product_id
GROUP BY c.customer_id, c.company_name;
```

## Files Created

1. **migration_add_sales_tables.sql**: Database migration script
2. **update_products_for_manufacturing.py**: Product classification and hierarchy creation
3. **generate_sales_data.py**: Sales data generation
4. **schema.sql**: Updated with all new tables and columns

## Verification

Check if everything is set up correctly:

```sql
-- Check finished products
SELECT COUNT(*) FROM products WHERE product_type = 'Finished Product';

-- Check linked raw materials
SELECT COUNT(*) FROM products WHERE product_type = 'Raw Material' AND finished_good_id IS NOT NULL;

-- Check sales orders
SELECT COUNT(*) FROM sales_orders;

-- Check profit margin calculation
SELECT 
    fp.product_name,
    COUNT(DISTINCT soi.so_id) as sales_count,
    SUM(soi.line_total) as revenue,
    SUM(poi.line_total) as cost
FROM products fp
LEFT JOIN sales_order_items soi ON fp.product_id = soi.product_id
LEFT JOIN products rm ON rm.finished_good_id = fp.product_id
LEFT JOIN purchase_order_items poi ON rm.product_id = poi.product_id
WHERE fp.product_type = 'Finished Product'
GROUP BY fp.product_id, fp.product_name
LIMIT 10;
```

## Next Steps

1. Update chatbot prompts to understand profit margin queries
2. Add profit margin views for common queries
3. Generate more finished products as needed
4. Link more raw materials to finished products

