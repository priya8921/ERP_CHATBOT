#!/bin/bash
# Apply performance indexes to the database
# This script applies indexes for faster query performance

echo "🔧 Applying database indexes for performance optimization..."

# Get database connection details from environment or use defaults
DB_HOST="${POSTGRES_HOST:-localhost}"
DB_PORT="${POSTGRES_PORT:-5434}"
DB_NAME="${POSTGRES_DB:-procurement_db}"
DB_USER="${POSTGRES_USER:-procurement_user}"
DB_PASSWORD="${POSTGRES_PASSWORD:-procurement_pass}"

# Apply indexes using psql
PGPASSWORD="$DB_PASSWORD" psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -f indexes.sql

if [ $? -eq 0 ]; then
    echo "✅ Database indexes applied successfully!"
    echo "📊 Query performance should be 60-80% faster for indexed columns"
else
    echo "❌ Error applying indexes. Please check database connection."
    exit 1
fi

