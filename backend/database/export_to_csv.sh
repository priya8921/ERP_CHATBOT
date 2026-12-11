#!/bin/bash
# Export all database tables to CSV files for Google Sheets import

# Create exports directory (relative to script location)
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPORTS_DIR="$SCRIPT_DIR/exports"
mkdir -p "$EXPORTS_DIR"

# Database connection details
DB_USER="procurement_user"
DB_NAME="procurement_db"
DB_HOST="localhost"
DB_PORT="5434"

echo "📊 Exporting database tables to CSV..."
echo ""

# List of tables to export
TABLES=(
    "purchase_orders"
    "suppliers"
    "products"
    "invoices"
    "contracts"
    "purchase_order_items"
    "invoice_items"
    "categories"
    "departments"
    "employees"
    "customers"
    "sales_orders"
    "sales_order_items"
    "sales_invoices"
    "sales_invoice_items"
)

# Export each table
for table in "${TABLES[@]}"; do
    echo "Exporting $table..."
    docker-compose exec -T postgres psql -U "$DB_USER" -d "$DB_NAME" -c "\copy (SELECT * FROM $table) TO STDOUT CSV HEADER" > "$EXPORTS_DIR/${table}.csv"
    
    # Count rows
    row_count=$(wc -l < "$EXPORTS_DIR/${table}.csv" | tr -d ' ')
    echo "  ✅ Exported $table ($row_count lines including header)"
done

echo ""
echo "✅ All tables exported to: $EXPORTS_DIR/"
echo ""
echo "📋 Files created:"
ls -lh "$EXPORTS_DIR"/*.csv | awk '{print "   • " $9 " (" $5 ")"}'
echo ""
echo "📤 To import to Google Sheets:"
echo "   1. Open Google Sheets"
echo "   2. File → Import"
echo "   3. Upload → Select CSV file from $EXPORTS_DIR/"
echo "   4. Click 'Import data'"

