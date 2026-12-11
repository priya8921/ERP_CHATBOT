#!/usr/bin/env python3
"""
Migrate categories to new hierarchical structure.
Clears existing categories and inserts new category hierarchy.
"""
import asyncio
import os
import sys
import asyncpg
from category_structure import generate_category_hierarchy

async def migrate_categories():
    """Migrate categories to new structure."""
    # Get database URL
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql://procurement_user:procurement_pass@localhost:5434/procurement_db"
    )
    
    try:
        # Create database connection
        conn = await asyncpg.connect(database_url)
        
        print("🔄 Starting category migration...")
        
        # Step 1: Clear existing categories (but preserve products by setting category_id to NULL first)
        print("  Clearing existing category assignments...")
        await conn.execute("""
            UPDATE products SET category_id = NULL WHERE category_id IS NOT NULL;
        """)
        
        print("  Deleting existing categories...")
        await conn.execute("""
            DELETE FROM categories;
        """)
        
        # Step 2: Generate new category hierarchy
        print("  Generating new category hierarchy...")
        categories = generate_category_hierarchy()
        print(f"  Generated {len(categories)} categories")
        
        # Step 3: Insert categories in order (parents first, then children)
        print("  Inserting categories...")
        inserted_count = 0
        
        # Create a map of category_id (string) to actual UUID for parent references
        category_id_map = {}
        
        for category_id, category_code, category_name, parent_category_id, description in categories:
            # Convert parent_category_id string to UUID if it exists
            parent_uuid = None
            if parent_category_id:
                parent_uuid = category_id_map.get(parent_category_id)
                if not parent_uuid:
                    # Parent not found, skip this category (shouldn't happen with correct order)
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
        
        print(f"✅ Successfully migrated {inserted_count} categories")
        
        # Step 4: Verify migration
        category_count = await conn.fetchval("SELECT COUNT(*) FROM categories")
        parent_count = await conn.fetchval("SELECT COUNT(*) FROM categories WHERE parent_category_id IS NULL")
        
        print(f"\n📊 Migration Summary:")
        print(f"  Total categories: {category_count}")
        print(f"  Parent categories: {parent_count}")
        print(f"  Subcategories: {category_count - parent_count}")
        
        await conn.close()
        
    except Exception as e:
        print(f"❌ Error during migration: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(migrate_categories())

