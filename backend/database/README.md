# Procurement Database Schema

## Overview
Realistic procurement database with **10 tables**, each containing **~10,000 rows** of sample data.

## Database Schema

### Tables

1. **suppliers** (10,000 rows)
   - Supplier information, contact details, ratings, credit limits
   - Types: Manufacturer, Distributor, Service Provider

2. **categories** (10,000 rows)
   - Product categories with hierarchical structure
   - Supports parent-child relationships

3. **products** (10,000 rows)
   - Product catalog with pricing, descriptions, categories
   - Linked to categories

4. **departments** (10,000 rows)
   - Organizational departments with budgets and cost centers

5. **employees** (10,000 rows)
   - Employee information, linked to departments
   - Requesters and approvers for purchase orders

6. **purchase_orders** (10,000 rows)
   - Purchase orders with suppliers, departments, employees
   - Status tracking, dates, amounts

7. **purchase_order_items** (10,000 rows)
   - Line items for purchase orders
   - Products, quantities, prices

8. **invoices** (10,000 rows)
   - Supplier invoices linked to purchase orders
   - Payment status tracking

9. **invoice_items** (10,000 rows)
   - Line items for invoices
   - Linked to products and purchase order items

10. **contracts** (10,000 rows)
    - Supplier contracts with dates and values
    - Status tracking (Active, Expired, Terminated)

## Relationships

```
suppliers ──┐
            ├──> purchase_orders ──> purchase_order_items ──> products
departments ─┘                        │
                                      │
employees ───────────────────────────┘
                                      │
                                      └──> invoices ──> invoice_items ──> products
                                      │
contracts ───────────────────────────┘
```

## Sample Queries

### Top Suppliers by Spend
```sql
SELECT 
    s.company_name,
    COUNT(DISTINCT po.po_id) as total_orders,
    SUM(po.total_amount) as total_spend
FROM suppliers s
LEFT JOIN purchase_orders po ON s.supplier_id = po.supplier_id
GROUP BY s.supplier_id, s.company_name
ORDER BY total_spend DESC
LIMIT 10;
```

### Department Spending
```sql
SELECT 
    d.department_name,
    COUNT(DISTINCT po.po_id) as total_orders,
    SUM(po.total_amount) as total_spend
FROM departments d
LEFT JOIN purchase_orders po ON d.department_id = po.department_id
GROUP BY d.department_id, d.department_name
ORDER BY total_spend DESC
LIMIT 10;
```

### Product Purchase Summary
```sql
SELECT 
    p.product_name,
    c.category_name,
    COUNT(DISTINCT poi.po_id) as times_ordered,
    SUM(poi.quantity) as total_quantity,
    SUM(poi.line_total) as total_value
FROM products p
JOIN categories c ON p.category_id = c.category_id
JOIN purchase_order_items poi ON p.product_id = poi.product_id
GROUP BY p.product_id, p.product_name, c.category_name
ORDER BY total_value DESC
LIMIT 10;
```

### Invoice Status Summary
```sql
SELECT 
    status,
    COUNT(*) as count,
    SUM(total_amount) as total_amount,
    SUM(CASE WHEN status = 'Paid' THEN total_amount ELSE 0 END) as paid_amount
FROM invoices
GROUP BY status
ORDER BY count DESC;
```

## Data Statistics

- **Total Tables**: 10
- **Total Rows**: ~100,000 (10,000 per table)
- **Database Size**: ~50-100 MB (estimated)
- **Relationships**: Fully normalized with foreign keys
- **Indexes**: Created on key columns for performance

## Files

- `schema.sql` - Database schema definition
- `populate_data.sql` - Generated SQL for data population
- `populate_simple.py` - Python script to generate data
- `generate_data.py` - Advanced data generation script (optional)

## Access

Connect to the database:
```bash
docker-compose exec postgres psql -U procurement_user -d procurement_db
```

Or from host:
```bash
psql -h localhost -p 5434 -U procurement_user -d procurement_db
```

Password: `procurement_pass`

