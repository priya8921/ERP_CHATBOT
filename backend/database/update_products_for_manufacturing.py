#!/usr/bin/env python3
"""
Update existing products to classify them as Raw Materials or Finished Products
and create product hierarchy linking raw materials to finished products.
"""
import random
import uuid
from datetime import datetime, timedelta
from decimal import Decimal
import psycopg2
from psycopg2.extras import execute_values
import os
from dotenv import load_dotenv

load_dotenv()

# Database connection
DB_CONFIG = {
    'host': os.getenv('REDIS_HOST', 'localhost').replace('redis-stack', 'localhost'),
    'port': 5434,
    'database': 'procurement_db',
    'user': 'procurement_user',
    'password': 'procurement_pass'
}

# Finished Product definitions with their raw materials
FINISHED_PRODUCTS = [
    {
        'name': 'Laptop Pro 15"',
        'code': 'FP-LAPTOP-15',
        'raw_materials': [
            {'name': 'Steel Sheet', 'quantity': 2.5, 'category': 'Raw Materials'},
            {'name': 'Plastic Pellet', 'quantity': 1.2, 'category': 'Raw Materials'},
            {'name': 'Circuit Board', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Display Panel 15"', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Battery Pack', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Keyboard Assembly', 'quantity': 1, 'category': 'Electronics'},
        ],
        'list_price': 1200.00,
        'standard_cost': 800.00
    },
    {
        'name': 'Laptop Pro 17"',
        'code': 'FP-LAPTOP-17',
        'raw_materials': [
            {'name': 'Steel Sheet', 'quantity': 3.0, 'category': 'Raw Materials'},
            {'name': 'Plastic Pellet', 'quantity': 1.5, 'category': 'Raw Materials'},
            {'name': 'Circuit Board', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Display Panel 17"', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Battery Pack', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Keyboard Assembly', 'quantity': 1, 'category': 'Electronics'},
        ],
        'list_price': 1500.00,
        'standard_cost': 1000.00
    },
    {
        'name': 'Backpack Standard',
        'code': 'FP-BACKPACK-STD',
        'raw_materials': [
            {'name': 'Cotton Fabric', 'quantity': 2.0, 'category': 'Textiles'},
            {'name': 'Zipper', 'quantity': 2, 'category': 'Raw Materials'},
            {'name': 'Buckle', 'quantity': 4, 'category': 'Raw Materials'},
            {'name': 'Foam Padding', 'quantity': 0.5, 'category': 'Raw Materials'},
            {'name': 'Thread', 'quantity': 0.2, 'category': 'Textiles'},
        ],
        'list_price': 50.00,
        'standard_cost': 25.00
    },
    {
        'name': 'Backpack Pro',
        'code': 'FP-BACKPACK-PRO',
        'raw_materials': [
            {'name': 'Nylon Fabric', 'quantity': 2.5, 'category': 'Textiles'},
            {'name': 'Zipper', 'quantity': 3, 'category': 'Raw Materials'},
            {'name': 'Buckle', 'quantity': 6, 'category': 'Raw Materials'},
            {'name': 'Foam Padding', 'quantity': 0.8, 'category': 'Raw Materials'},
            {'name': 'Thread', 'quantity': 0.3, 'category': 'Textiles'},
            {'name': 'Leather Trim', 'quantity': 0.5, 'category': 'Textiles'},
        ],
        'list_price': 80.00,
        'standard_cost': 40.00
    },
    {
        'name': 'Smartphone Pro',
        'code': 'FP-SMARTPHONE-PRO',
        'raw_materials': [
            {'name': 'Aluminum Frame', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Glass Screen', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Circuit Board', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Battery Cell', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Camera Module', 'quantity': 2, 'category': 'Electronics'},
        ],
        'list_price': 900.00,
        'standard_cost': 600.00
    },
    {
        'name': 'Office Chair Standard',
        'code': 'FP-CHAIR-STD',
        'raw_materials': [
            {'name': 'Steel Frame', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Foam Cushion', 'quantity': 2, 'category': 'Raw Materials'},
            {'name': 'Fabric Cover', 'quantity': 1.5, 'category': 'Textiles'},
            {'name': 'Wheels', 'quantity': 5, 'category': 'Raw Materials'},
            {'name': 'Gas Lift', 'quantity': 1, 'category': 'Raw Materials'},
        ],
        'list_price': 150.00,
        'standard_cost': 75.00
    },
    {
        'name': 'Office Chair Pro',
        'code': 'FP-CHAIR-PRO',
        'raw_materials': [
            {'name': 'Aluminum Frame', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Memory Foam Cushion', 'quantity': 2.5, 'category': 'Raw Materials'},
            {'name': 'Leather Cover', 'quantity': 2, 'category': 'Textiles'},
            {'name': 'Wheels', 'quantity': 5, 'category': 'Raw Materials'},
            {'name': 'Gas Lift', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Lumbar Support', 'quantity': 1, 'category': 'Raw Materials'},
        ],
        'list_price': 300.00,
        'standard_cost': 150.00
    },
    {
        'name': 'Desk Lamp LED',
        'code': 'FP-LAMP-LED',
        'raw_materials': [
            {'name': 'Aluminum Base', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'LED Strip', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Plastic Shade', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Power Adapter', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Switch', 'quantity': 1, 'category': 'Electronics'},
        ],
        'list_price': 45.00,
        'standard_cost': 20.00
    },
    {
        'name': 'Monitor 24"',
        'code': 'FP-MONITOR-24',
        'raw_materials': [
            {'name': 'LCD Panel 24"', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Plastic Bezel', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Stand Base', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Power Board', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'HDMI Cable', 'quantity': 1, 'category': 'Electronics'},
        ],
        'list_price': 200.00,
        'standard_cost': 120.00
    },
    {
        'name': 'Monitor 27"',
        'code': 'FP-MONITOR-27',
        'raw_materials': [
            {'name': 'LCD Panel 27"', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Plastic Bezel', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Stand Base', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Power Board', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'HDMI Cable', 'quantity': 1, 'category': 'Electronics'},
        ],
        'list_price': 300.00,
        'standard_cost': 180.00
    }
]

def get_category_id(cursor, category_name):
    """Get category ID by name"""
    cursor.execute("SELECT category_id FROM categories WHERE category_name = %s LIMIT 1", (category_name,))
    result = cursor.fetchone()
    return result[0] if result else None

def create_finished_products(cursor, conn):
    """Create finished products and link raw materials"""
    print("\n📦 Creating finished products and product hierarchy...")
    
    finished_product_ids = {}
    
    for fp_def in FINISHED_PRODUCTS:
        # Get or create category for finished products
        category_id = get_category_id(cursor, 'IT Equipment') or get_category_id(cursor, 'Electronics')
        if not category_id:
            # Get any category as fallback
            cursor.execute("SELECT category_id FROM categories LIMIT 1")
            result = cursor.fetchone()
            category_id = result[0] if result else None
        
        # Create finished product
        fp_id = str(uuid.uuid4())
        cursor.execute("""
            INSERT INTO products (product_id, product_code, product_name, description, category_id,
                unit_of_measure, standard_cost, list_price, status, product_type, finished_good_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            fp_id,
            fp_def['code'],
            fp_def['name'],
            f"Finished product: {fp_def['name']}",
            category_id,
            'EA',
            fp_def['standard_cost'],
            fp_def['list_price'],
            'Active',
            'Finished Product',
            None
        ))
        
        finished_product_ids[fp_def['code']] = fp_id
        print(f"  ✅ Created finished product: {fp_def['name']}")
        
        # Link raw materials to this finished product
        for rm_def in fp_def['raw_materials']:
            # Find existing raw material product by name pattern
            cursor.execute("""
                SELECT product_id, product_name FROM products 
                WHERE product_name ILIKE %s 
                AND product_type = 'Raw Material'
                LIMIT 1
            """, (f"%{rm_def['name']}%",))
            
            result = cursor.fetchone()
            if result:
                rm_product_id, rm_name = result
                # Update the raw material to link to finished product
                cursor.execute("""
                    UPDATE products 
                    SET finished_good_id = %s
                    WHERE product_id = %s
                """, (fp_id, rm_product_id))
                print(f"    🔗 Linked {rm_name} → {fp_def['name']}")
            else:
                # Create new raw material if not found
                rm_category_id = get_category_id(cursor, rm_def['category'])
                if not rm_category_id:
                    cursor.execute("SELECT category_id FROM categories WHERE category_name = 'Raw Materials' LIMIT 1")
                    result = cursor.fetchone()
                    rm_category_id = result[0] if result else category_id
                
                rm_id = str(uuid.uuid4())
                cursor.execute("""
                    INSERT INTO products (product_id, product_code, product_name, description, category_id,
                        unit_of_measure, standard_cost, list_price, status, product_type, finished_good_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    rm_id,
                    f"RM-{rm_def['name'].upper().replace(' ', '-')[:20]}",
                    rm_def['name'],
                    f"Raw material for {fp_def['name']}",
                    rm_category_id,
                    'EA',
                    round(random.uniform(5, 50), 2),
                    round(random.uniform(10, 100), 2),
                    'Active',
                    'Raw Material',
                    fp_id
                ))
                print(f"    ✨ Created raw material: {rm_def['name']} → {fp_def['name']}")
    
    conn.commit()
    print(f"\n✅ Created {len(FINISHED_PRODUCTS)} finished products with linked raw materials")
    return finished_product_ids

def classify_existing_products(cursor, conn):
    """Classify existing products as Raw Materials or Finished Products"""
    print("\n🏷️  Classifying existing products...")
    
    # Get category IDs
    cursor.execute("SELECT category_id, category_name FROM categories")
    categories = {row[1]: row[0] for row in cursor.fetchall()}
    
    # Classify products based on category
    raw_material_categories = ['Raw Materials', 'Packaging', 'Chemicals', 'Textiles', 'Construction Materials']
    finished_product_categories = ['IT Equipment', 'Electronics', 'Furniture']
    
    # Update products based on category
    for cat_name, cat_id in categories.items():
        if cat_name in raw_material_categories:
            cursor.execute("""
                UPDATE products 
                SET product_type = 'Raw Material'
                WHERE category_id = %s AND product_type IS NULL
            """, (cat_id,))
            count = cursor.rowcount
            if count > 0:
                print(f"  📦 Classified {count} products in '{cat_name}' as Raw Materials")
        
        elif cat_name in finished_product_categories:
            cursor.execute("""
                UPDATE products 
                SET product_type = 'Finished Product',
                    finished_good_id = NULL
                WHERE category_id = %s AND product_type IS NULL
            """, (cat_id,))
            count = cursor.rowcount
            if count > 0:
                print(f"  🎯 Classified {count} products in '{cat_name}' as Finished Products")
    
    # Default remaining to Raw Material
    cursor.execute("""
        UPDATE products 
        SET product_type = 'Raw Material'
        WHERE product_type IS NULL
    """)
    remaining = cursor.rowcount
    if remaining > 0:
        print(f"  📦 Classified {remaining} remaining products as Raw Materials")
    
    conn.commit()
    print("✅ Product classification complete")

def update_procurement_links(cursor, conn, finished_product_ids):
    """Update purchase_order_items and invoice_items with finished_good_id"""
    print("\n🔗 Updating procurement links to finished products...")
    
    # Update purchase_order_items
    cursor.execute("""
        UPDATE purchase_order_items poi
        SET finished_good_id = p.finished_good_id
        FROM products p
        WHERE poi.product_id = p.product_id
        AND p.finished_good_id IS NOT NULL
        AND poi.finished_good_id IS NULL
    """)
    po_count = cursor.rowcount
    print(f"  ✅ Updated {po_count} purchase order items")
    
    # Update invoice_items
    cursor.execute("""
        UPDATE invoice_items ii
        SET finished_good_id = p.finished_good_id
        FROM products p
        WHERE ii.product_id = p.product_id
        AND p.finished_good_id IS NOT NULL
        AND ii.finished_good_id IS NULL
    """)
    inv_count = cursor.rowcount
    print(f"  ✅ Updated {inv_count} invoice items")
    
    conn.commit()
    print("✅ Procurement links updated")

def main():
    print("🔄 Updating products for manufacturing integration...")
    print("=" * 60)
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        print("✅ Connected to database")
        
        cursor = conn.cursor()
        
        # Step 1: Classify existing products
        classify_existing_products(cursor, conn)
        
        # Step 2: Create finished products and link raw materials
        finished_product_ids = create_finished_products(cursor, conn)
        
        # Step 3: Update procurement links
        update_procurement_links(cursor, conn, finished_product_ids)
        
        # Summary
        cursor.execute("SELECT COUNT(*) FROM products WHERE product_type = 'Finished Product'")
        fp_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM products WHERE product_type = 'Raw Material' AND finished_good_id IS NOT NULL")
        linked_rm_count = cursor.fetchone()[0]
        
        print("\n" + "=" * 60)
        print("📊 SUMMARY:")
        print(f"  • Finished Products: {fp_count}")
        print(f"  • Raw Materials linked to finished products: {linked_rm_count}")
        print("=" * 60)
        
        conn.close()
        print("\n✅ Product update complete!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

