#!/bin/bash
# Complete setup script for Manufacturing ERP integration
# This script runs all necessary steps to integrate sales with procurement

set -e  # Exit on error

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo "🏭 Manufacturing ERP Integration Setup"
echo "============================================================"
echo ""

# Step 1: Run migration
echo "📝 Step 1: Running database migration..."
if docker-compose ps postgres | grep -q "Up"; then
    docker-compose exec -T postgres psql -U procurement_user -d procurement_db < migration_add_sales_tables.sql
    echo "✅ Migration complete"
else
    echo "⚠️  Docker not running. Please run migration manually:"
    echo "   psql -U procurement_user -d procurement_db -h localhost -p 5434 < migration_add_sales_tables.sql"
    exit 1
fi

echo ""

# Step 2: Update products
echo "🏷️  Step 2: Updating products for manufacturing..."
python3 update_products_for_manufacturing.py
echo "✅ Products updated"

echo ""

# Step 3: Generate sales data
echo "🛒 Step 3: Generating sales data..."
python3 generate_sales_data.py
echo "✅ Sales data generated"

echo ""
echo "============================================================"
echo "🎉 Manufacturing ERP integration complete!"
echo ""
echo "📊 Summary:"
echo "  • Sales tables created"
echo "  • Products classified and linked"
echo "  • Sales data generated"
echo ""
echo "💡 Next steps:"
echo "  1. Test profit margin queries"
echo "  2. Update chatbot to understand sales queries"
echo "  3. Verify data with: SELECT COUNT(*) FROM sales_orders;"
echo ""

