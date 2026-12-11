# Viewing Database Tables and ER Diagrams

## Quick Commands

### List All Tables
```bash
docker-compose exec postgres psql -U procurement_user -d procurement_db -c "\dt+"
```

### View Table Structure
```bash
docker-compose exec postgres psql -U procurement_user -d procurement_db -c "\d table_name"
```

### View All Table Structures
```bash
docker-compose exec postgres psql -U procurement_user -d procurement_db -c "\d+"
```

### Get Row Counts
```bash
docker-compose exec postgres psql -U procurement_user -d procurement_db -c "
SELECT 'suppliers' as table_name, COUNT(*) FROM suppliers
UNION ALL SELECT 'categories', COUNT(*) FROM categories
UNION ALL SELECT 'products', COUNT(*) FROM products
UNION ALL SELECT 'departments', COUNT(*) FROM departments
UNION ALL SELECT 'employees', COUNT(*) FROM employees
UNION ALL SELECT 'purchase_orders', COUNT(*) FROM purchase_orders
UNION ALL SELECT 'purchase_order_items', COUNT(*) FROM purchase_order_items
UNION ALL SELECT 'invoices', COUNT(*) FROM invoices
UNION ALL SELECT 'invoice_items', COUNT(*) FROM invoice_items
UNION ALL SELECT 'contracts', COUNT(*) FROM contracts;
"
```

## ER Diagram Viewing Options

### 1. HTML Viewer (Easiest)
Open `view_database.html` in your browser:
```bash
open backend/database/view_database.html
```

### 2. Mermaid Live Editor (Online)
1. Go to: https://mermaid.live/
2. Open `backend/database/er_diagram.mmd`
3. Copy and paste the content
4. View the interactive diagram

### 3. VS Code
1. Install extension: "Markdown Preview Mermaid Support"
2. Open `backend/database/er_diagram.mmd`
3. Use Markdown preview to view

### 4. Database GUI Tools

#### DBeaver (Free, Recommended)
```bash
# Download from: https://dbeaver.io/
# Connection details:
Host: localhost
Port: 5434
Database: procurement_db
User: procurement_user
Password: procurement_pass
```

#### pgAdmin
```bash
# Download from: https://www.pgadmin.org/
# Same connection details as above
```

#### DataGrip (JetBrains)
```bash
# Download from: https://www.jetbrains.com/datagrip/
# Same connection details as above
```

## Files Generated

- `er_diagram.mmd` - Mermaid format (for online/viewers)
- `er_diagram.dot` - Graphviz format (for command-line tools)
- `view_database.html` - Interactive HTML viewer
- `view_tables.sql` - SQL queries to explore schema

## Quick Access

```bash
# Interactive psql session
docker-compose exec postgres psql -U procurement_user -d procurement_db

# Then use:
\dt          # List tables
\d table     # Describe table
\di          # List indexes
\df          # List functions
\dv          # List views
\q           # Quit
```
