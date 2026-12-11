# Viewing Database Tables - Guide

## 📊 Multiple Ways to View Your Database Tables

### Option 1: Export to CSV (Recommended for Google Sheets) ✅

**Quick Export:**
```bash
cd /Users/krishnapriyachilka/Downloads/AJAN_PROJ
python3 backend/database/export_to_csv.py
```

This will create CSV files in `database/exports/` that you can import directly into Google Sheets!

**Import to Google Sheets:**
1. Open Google Sheets
2. File → Import
3. Upload → Select the CSV file
4. Choose import settings
5. Click "Import data"

---

### Option 2: Direct PostgreSQL Access

**Connect via psql:**
```bash
docker-compose exec postgres psql -U procurement_user -d procurement_db
```

**Useful commands:**
```sql
-- List all tables
\dt

-- View table structure
\d table_name

-- View first 10 rows
SELECT * FROM table_name LIMIT 10;

-- Count rows
SELECT COUNT(*) FROM table_name;

-- Export single table to CSV
\copy (SELECT * FROM table_name) TO '/tmp/table_name.csv' CSV HEADER;
```

---

### Option 3: Using pgAdmin (GUI Tool)

1. Install pgAdmin: https://www.pgadmin.org/download/
2. Create new server connection:
   - Host: `localhost`
   - Port: `5434`
   - Database: `procurement_db`
   - Username: `procurement_user`
   - Password: `procurement_pass`
3. Browse tables in the GUI
4. Right-click table → Export/Import → Export to CSV

---

### Option 4: Python Script (Interactive)

```python
import asyncpg
import pandas as pd

async def view_table(table_name):
    conn = await asyncpg.connect(
        host='localhost',
        port=5434,
        database='procurement_db',
        user='procurement_user',
        password='procurement_pass'
    )
    
    rows = await conn.fetch(f'SELECT * FROM "{table_name}" LIMIT 100')
    df = pd.DataFrame(rows)
    print(df)
    
    await conn.close()

# Usage
import asyncio
asyncio.run(view_table('purchase_orders'))
```

---

### Option 5: Quick Preview via Terminal

```bash
# View table structure
docker-compose exec postgres psql -U procurement_user -d procurement_db -c "\d purchase_orders"

# View first 5 rows
docker-compose exec postgres psql -U procurement_user -d procurement_db -c "SELECT * FROM purchase_orders LIMIT 5;"

# Count rows
docker-compose exec postgres psql -U procurement_user -d procurement_db -c "SELECT COUNT(*) FROM purchase_orders;"
```

---

## 📋 Available Tables

Your database contains these tables:
- `purchase_orders` - Main purchase order data
- `suppliers` - Supplier information
- `products` - Product catalog
- `invoices` - Invoice records
- `contracts` - Contract information
- `order_items` - Individual order line items
- `shipments` - Shipment tracking
- `payments` - Payment records
- `categories` - Product categories
- `departments` - Department information

Each table has approximately 10,000 rows.

---

## 🚀 Quick Start for Google Sheets

1. **Export all tables:**
   ```bash
   python3 backend/database/export_to_csv.py
   ```

2. **Open Google Sheets:**
   - Go to https://sheets.google.com
   - Click "Blank" to create new sheet

3. **Import CSV:**
   - File → Import
   - Upload → Select CSV file from `database/exports/`
   - Choose "Replace spreadsheet" or "Insert new sheet(s)"
   - Click "Import data"

4. **Repeat for each table** you want to view

---

## 💡 Tips

- **Large tables:** Google Sheets has a 10 million cell limit. If a table is too large, you can:
  - Export with LIMIT: `SELECT * FROM table_name LIMIT 10000`
  - Use filters in the export script
  - Split into multiple sheets

- **Data refresh:** To get updated data, re-run the export script

- **Formatting:** Google Sheets will auto-detect data types (dates, numbers, etc.)

