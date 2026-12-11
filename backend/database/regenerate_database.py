#!/usr/bin/env python3
"""
Master script to regenerate the entire database with new category structure.
This script:
1. Clears all existing data
2. Migrates categories to new structure
3. Regenerates all data with realistic names
"""
import asyncio
import os
import sys
import asyncpg
import subprocess
from pathlib import Path

# Get database URL
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://procurement_user:procurement_pass@localhost:5434/procurement_db"
)

async def clear_all_data(conn):
    """Clear all existing data from tables."""
    print("🔄 Clearing all existing data...")
    
    # Clear in reverse dependency order
    tables = [
        "invoice_items",
        "invoices", 
        "purchase_order_items",
        "purchase_orders",
        "contracts",
        "employees",
        "products",
        "categories",
        "departments",
        "suppliers"
    ]
    
    for table in tables:
        try:
            await conn.execute(f"TRUNCATE TABLE {table} CASCADE;")
            print(f"  ✓ Cleared {table}")
        except Exception as e:
            print(f"  ⚠️  Warning clearing {table}: {e}")
    
    print("✅ All data cleared!\n")

async def migrate_categories(conn):
    """Migrate categories to new structure."""
    print("📦 Migrating categories to new structure...")
    
    try:
        # Import and run category migration
        from category_structure import generate_category_hierarchy
        
        categories = generate_category_hierarchy()
        print(f"  Generated {len(categories)} categories")
        
        # Create a map of category_id (string) to actual UUID for parent references
        category_id_map = {}
        
        inserted_count = 0
        for category_id, category_code, category_name, parent_category_id, description in categories:
            # Convert parent_category_id string to UUID if it exists
            parent_uuid = None
            if parent_category_id:
                parent_uuid = category_id_map.get(parent_category_id)
                if not parent_uuid:
                    print(f"    ⚠️  Warning: Parent not found for {category_name}, skipping")
                    continue
            
            # Insert category
            actual_uuid = await conn.fetchval("""
                INSERT INTO categories (category_id, category_code, category_name, parent_category_id, description)
                VALUES ($1::uuid, $2, $3, $4, $5)
                RETURNING category_id
            """, category_id, category_code, category_name, parent_uuid, description)
            
            category_id_map[category_id] = actual_uuid
            inserted_count += 1
            
            if inserted_count % 50 == 0:
                print(f"    Inserted {inserted_count} categories...")
        
        print(f"✅ Successfully migrated {inserted_count} categories\n")
        
        # Verify
        category_count = await conn.fetchval("SELECT COUNT(*) FROM categories")
        parent_count = await conn.fetchval("SELECT COUNT(*) FROM categories WHERE parent_category_id IS NULL")
        print(f"📊 Category Summary:")
        print(f"  Total categories: {category_count}")
        print(f"  Parent categories: {parent_count}")
        print(f"  Subcategories: {category_count - parent_count}\n")
        
    except Exception as e:
        print(f"❌ Error during category migration: {e}")
        import traceback
        traceback.print_exc()
        raise

async def regenerate_data(conn):
    """Regenerate all data using generate_data.py script."""
    print("🔄 Regenerating all data...")
    
    # Get the directory of this script
    script_dir = Path(__file__).parent
    generate_data_script = script_dir / "generate_data.py"
    
    if not generate_data_script.exists():
        print(f"❌ Error: {generate_data_script} not found")
        return False
    
    print(f"  Running {generate_data_script}...")
    
    try:
        # Run the generate_data.py script
        # Since it uses psycopg2 (synchronous), we'll run it as a subprocess
        result = subprocess.run(
            [sys.executable, str(generate_data_script)],
            cwd=str(script_dir),
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print("✅ Data regeneration completed successfully!")
            print(result.stdout)
            return True
        else:
            print(f"❌ Error during data regeneration:")
            print(result.stderr)
            return False
            
    except Exception as e:
        print(f"❌ Error running data generation script: {e}")
        import traceback
        traceback.print_exc()
        return False

async def verify_data(conn):
    """Verify the regenerated data."""
    print("🔍 Verifying regenerated data...")
    
    checks = {
        "Suppliers": "SELECT COUNT(*) FROM suppliers",
        "Categories": "SELECT COUNT(*) FROM categories",
        "Products": "SELECT COUNT(*) FROM products",
        "Departments": "SELECT COUNT(*) FROM departments",
        "Employees": "SELECT COUNT(*) FROM employees",
        "Purchase Orders": "SELECT COUNT(*) FROM purchase_orders",
        "Invoices": "SELECT COUNT(*) FROM invoices"
    }
    
    print("\n📊 Data Summary:")
    for name, query in checks.items():
        try:
            count = await conn.fetchval(query)
            status = "✅" if count > 0 else "⚠️"
            print(f"  {status} {name}: {count:,}")
        except Exception as e:
            print(f"  ❌ {name}: Error - {e}")
    
    # Check category hierarchy
    print("\n📁 Category Hierarchy:")
    try:
        parent_count = await conn.fetchval("SELECT COUNT(*) FROM categories WHERE parent_category_id IS NULL")
        child_count = await conn.fetchval("SELECT COUNT(*) FROM categories WHERE parent_category_id IS NOT NULL")
        print(f"  Parent categories: {parent_count}")
        print(f"  Child categories: {child_count}")
        
        # Show sample parent categories
        parents = await conn.fetch("""
            SELECT category_name FROM categories 
            WHERE parent_category_id IS NULL 
            ORDER BY category_name 
            LIMIT 10
        """)
        if parents:
            print(f"\n  Sample parent categories:")
            for row in parents:
                print(f"    - {row['category_name']}")
    except Exception as e:
        print(f"  ⚠️  Error checking hierarchy: {e}")
    
    # Check products have categories
    print("\n🔗 Product-Category Relationships:")
    try:
        products_with_cat = await conn.fetchval("""
            SELECT COUNT(*) FROM products WHERE category_id IS NOT NULL
        """)
        total_products = await conn.fetchval("SELECT COUNT(*) FROM products")
        percentage = (products_with_cat / total_products * 100) if total_products > 0 else 0
        print(f"  Products with categories: {products_with_cat:,} / {total_products:,} ({percentage:.1f}%)")
    except Exception as e:
        print(f"  ⚠️  Error checking product categories: {e}")
    
    print()

async def main():
    """Main regeneration process."""
    print("=" * 60)
    print("🔄 DATABASE REGENERATION")
    print("=" * 60)
    print()
    
    try:
        # Connect to database
        print("📡 Connecting to database...")
        conn = await asyncpg.connect(DATABASE_URL)
        print("✅ Connected successfully!\n")
        
        # Step 1: Clear all data
        await clear_all_data(conn)
        
        # Step 2: Migrate categories
        await migrate_categories(conn)
        
        # Step 3: Regenerate all data
        success = await regenerate_data(conn)
        
        if not success:
            print("❌ Data regeneration failed. Please check errors above.")
            await conn.close()
            sys.exit(1)
        
        # Step 4: Verify data
        await verify_data(conn)
        
        await conn.close()
        
        print("=" * 60)
        print("✅ DATABASE REGENERATION COMPLETE!")
        print("=" * 60)
        print("\nThe database has been successfully regenerated with:")
        print("  ✓ New hierarchical category structure")
        print("  ✓ Realistic supplier names")
        print("  ✓ Realistic product names matching categories")
        print("  ✓ All relationships maintained")
        
    except Exception as e:
        print(f"\n❌ Fatal error during regeneration: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())

