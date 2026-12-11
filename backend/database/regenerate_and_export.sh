#!/bin/bash
# Regenerate database with 5-year data and export to CSV

set -e  # Exit on error

echo "🔄 Regenerating database with 5-year data..."
echo ""

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# Step 1: Remove old CSV files
echo "📁 Step 1: Removing old CSV files..."
mkdir -p exports
rm -f exports/*.csv 2>/dev/null || true
echo "✅ Old CSV files removed"
echo ""

# Step 2: Generate SQL file with 5-year data
echo "📝 Step 2: Generating SQL file with 5-year data..."
python3 populate_simple.py
echo ""

# Step 3: Load data into database
echo "💾 Step 3: Loading data into database..."
cat populate_data.sql | docker-compose exec -T postgres psql -U procurement_user -d procurement_db
echo "✅ Data loaded successfully"
echo ""

# Step 4: Export to CSV
echo "📊 Step 4: Exporting tables to CSV..."
bash "$SCRIPT_DIR/export_to_csv.sh"
echo ""

echo "🎉 Done! New CSV files with 5-year data are in: $SCRIPT_DIR/exports/"
echo ""
echo "📋 Summary:"
ls -lh exports/*.csv 2>/dev/null | awk '{print "   • " $9 " (" $5 ")"}' || echo "   No CSV files found"

