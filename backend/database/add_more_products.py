#!/usr/bin/env python3
"""
Add more finished products and raw materials to the existing database.
This script appends new products without deleting existing ones.
"""
import random
import uuid
from datetime import datetime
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

# Additional Finished Products with their raw materials
ADDITIONAL_FINISHED_PRODUCTS = [
    {
        'name': 'Gaming Laptop Pro',
        'code': 'FP-GAMING-LAPTOP',
        'raw_materials': [
            {'name': 'Steel Sheet', 'quantity': 3.0, 'category': 'Raw Materials'},
            {'name': 'Plastic Pellet', 'quantity': 1.8, 'category': 'Raw Materials'},
            {'name': 'High-End Circuit Board', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Gaming Display Panel 17"', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'High Capacity Battery', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'RGB Keyboard', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Cooling Fan', 'quantity': 2, 'category': 'Electronics'},
        ],
        'list_price': 2000.00,
        'standard_cost': 1300.00
    },
    {
        'name': 'Tablet Pro 12"',
        'code': 'FP-TABLET-12',
        'raw_materials': [
            {'name': 'Aluminum Frame', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Glass Screen', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Circuit Board', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Battery Cell', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Touch Panel', 'quantity': 1, 'category': 'Electronics'},
        ],
        'list_price': 600.00,
        'standard_cost': 400.00
    },
    {
        'name': 'Wireless Mouse Pro',
        'code': 'FP-MOUSE-WIRELESS',
        'raw_materials': [
            {'name': 'Plastic Housing', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Circuit Board', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Battery Cell', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Optical Sensor', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Scroll Wheel', 'quantity': 1, 'category': 'Raw Materials'},
        ],
        'list_price': 45.00,
        'standard_cost': 20.00
    },
    {
        'name': 'Mechanical Keyboard',
        'code': 'FP-KEYBOARD-MECH',
        'raw_materials': [
            {'name': 'Aluminum Frame', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Key Switches', 'quantity': 104, 'category': 'Electronics'},
            {'name': 'Keycaps', 'quantity': 104, 'category': 'Raw Materials'},
            {'name': 'Circuit Board', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'USB Cable', 'quantity': 1, 'category': 'Electronics'},
        ],
        'list_price': 120.00,
        'standard_cost': 60.00
    },
    {
        'name': 'Travel Backpack',
        'code': 'FP-BACKPACK-TRAVEL',
        'raw_materials': [
            {'name': 'Nylon Fabric', 'quantity': 3.0, 'category': 'Textiles'},
            {'name': 'Zipper', 'quantity': 4, 'category': 'Raw Materials'},
            {'name': 'Buckle', 'quantity': 8, 'category': 'Raw Materials'},
            {'name': 'Foam Padding', 'quantity': 1.2, 'category': 'Raw Materials'},
            {'name': 'Thread', 'quantity': 0.5, 'category': 'Textiles'},
            {'name': 'Leather Trim', 'quantity': 0.8, 'category': 'Textiles'},
            {'name': 'Shoulder Strap', 'quantity': 2, 'category': 'Textiles'},
        ],
        'list_price': 100.00,
        'standard_cost': 50.00
    },
    {
        'name': 'Laptop Stand',
        'code': 'FP-STAND-LAPTOP',
        'raw_materials': [
            {'name': 'Aluminum Base', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Steel Rod', 'quantity': 2, 'category': 'Raw Materials'},
            {'name': 'Rubber Feet', 'quantity': 4, 'category': 'Raw Materials'},
            {'name': 'Adjustment Mechanism', 'quantity': 1, 'category': 'Raw Materials'},
        ],
        'list_price': 35.00,
        'standard_cost': 15.00
    },
    {
        'name': 'USB-C Hub',
        'code': 'FP-HUB-USBC',
        'raw_materials': [
            {'name': 'Plastic Housing', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Circuit Board', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'USB-C Connector', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'HDMI Port', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'USB-A Ports', 'quantity': 3, 'category': 'Electronics'},
        ],
        'list_price': 55.00,
        'standard_cost': 25.00
    },
    {
        'name': 'Webcam HD',
        'code': 'FP-WEBCAM-HD',
        'raw_materials': [
            {'name': 'Plastic Housing', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Camera Module', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'USB Cable', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Mount Clip', 'quantity': 1, 'category': 'Raw Materials'},
        ],
        'list_price': 75.00,
        'standard_cost': 35.00
    },
    {
        'name': 'Desk Organizer',
        'code': 'FP-DESK-ORG',
        'raw_materials': [
            {'name': 'Plastic Tray', 'quantity': 5, 'category': 'Raw Materials'},
            {'name': 'Steel Frame', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Label Holder', 'quantity': 5, 'category': 'Raw Materials'},
        ],
        'list_price': 25.00,
        'standard_cost': 10.00
    },
    {
        'name': 'Monitor Stand Dual',
        'code': 'FP-STAND-DUAL',
        'raw_materials': [
            {'name': 'Steel Base', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Aluminum Arms', 'quantity': 2, 'category': 'Raw Materials'},
            {'name': 'VESA Mount', 'quantity': 2, 'category': 'Raw Materials'},
            {'name': 'Cable Management', 'quantity': 1, 'category': 'Raw Materials'},
        ],
        'list_price': 150.00,
        'standard_cost': 75.00
    },
    {
        'name': 'Wireless Headset',
        'code': 'FP-HEADSET-WIRELESS',
        'raw_materials': [
            {'name': 'Plastic Headband', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Foam Ear Pads', 'quantity': 2, 'category': 'Raw Materials'},
            {'name': 'Speaker Drivers', 'quantity': 2, 'category': 'Electronics'},
            {'name': 'Battery Pack', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Bluetooth Module', 'quantity': 1, 'category': 'Electronics'},
            {'name': 'Microphone', 'quantity': 1, 'category': 'Electronics'},
        ],
        'list_price': 150.00,
        'standard_cost': 75.00
    },
    {
        'name': 'Standing Desk Converter',
        'code': 'FP-DESK-CONVERTER',
        'raw_materials': [
            {'name': 'Steel Frame', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Aluminum Legs', 'quantity': 4, 'category': 'Raw Materials'},
            {'name': 'Desktop Surface', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Gas Lift', 'quantity': 2, 'category': 'Raw Materials'},
            {'name': 'Control Panel', 'quantity': 1, 'category': 'Electronics'},
        ],
        'list_price': 250.00,
        'standard_cost': 125.00
    },
    {
        'name': 'Laptop Sleeve',
        'code': 'FP-SLEEVE-LAPTOP',
        'raw_materials': [
            {'name': 'Neoprene Fabric', 'quantity': 1.5, 'category': 'Textiles'},
            {'name': 'Zipper', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Padding', 'quantity': 0.3, 'category': 'Raw Materials'},
            {'name': 'Thread', 'quantity': 0.1, 'category': 'Textiles'},
        ],
        'list_price': 30.00,
        'standard_cost': 12.00
    },
    {
        'name': 'Phone Stand',
        'code': 'FP-STAND-PHONE',
        'raw_materials': [
            {'name': 'Aluminum Base', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Adjustable Arm', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Phone Holder', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Rubber Grip', 'quantity': 1, 'category': 'Raw Materials'},
        ],
        'list_price': 20.00,
        'standard_cost': 8.00
    },
    {
        'name': 'Cable Management Box',
        'code': 'FP-CABLE-BOX',
        'raw_materials': [
            {'name': 'Plastic Box', 'quantity': 1, 'category': 'Raw Materials'},
            {'name': 'Cable Ties', 'quantity': 10, 'category': 'Raw Materials'},
            {'name': 'Velcro Straps', 'quantity': 5, 'category': 'Raw Materials'},
        ],
        'list_price': 15.00,
        'standard_cost': 6.00
    }
]

def get_category_id(cursor, category_name):
    """Get category ID by name"""
    cursor.execute("SELECT category_id FROM categories WHERE category_name = %s LIMIT 1", (category_name,))
    result = cursor.fetchone()
    return result[0] if result else None

def get_existing_product(cursor, product_code):
    """Check if product already exists"""
    cursor.execute("SELECT product_id FROM products WHERE product_code = %s", (product_code,))
    result = cursor.fetchone()
    return result[0] if result else None

def create_finished_products(cursor, conn):
    """Create additional finished products and link raw materials"""
    print("\n📦 Adding more finished products and raw materials...")
    
    finished_product_ids = {}
    created_count = 0
    skipped_count = 0
    
    for fp_def in ADDITIONAL_FINISHED_PRODUCTS:
        # Check if already exists
        existing_id = get_existing_product(cursor, fp_def['code'])
        if existing_id:
            print(f"  ⏭️  Skipped (already exists): {fp_def['name']}")
            skipped_count += 1
            finished_product_ids[fp_def['code']] = existing_id
            continue
        
        # Get category for finished products
        category_id = get_category_id(cursor, 'IT Equipment') or get_category_id(cursor, 'Electronics')
        if not category_id:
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
        created_count += 1
        print(f"  ✅ Created finished product: {fp_def['name']}")
        
        # Link raw materials to this finished product
        for rm_def in fp_def['raw_materials']:
            # Try to find existing raw material by name pattern
            cursor.execute("""
                SELECT product_id, product_name FROM products 
                WHERE product_name ILIKE %s 
                AND product_type = 'Raw Material'
                AND finished_good_id IS NULL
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
                print(f"    🔗 Linked existing {rm_name} → {fp_def['name']}")
            else:
                # Create new raw material if not found
                rm_category_id = get_category_id(cursor, rm_def['category'])
                if not rm_category_id:
                    cursor.execute("SELECT category_id FROM categories WHERE category_name = 'Raw Materials' LIMIT 1")
                    result = cursor.fetchone()
                    rm_category_id = result[0] if result else category_id
                
                rm_id = str(uuid.uuid4())
                rm_name_clean = rm_def['name'].upper().replace(' ', '-').replace('"', '')
                rm_code = f"RM-{rm_name_clean[:25]}"
                
                # Check if raw material code already exists
                cursor.execute("SELECT product_id FROM products WHERE product_code = %s", (rm_code,))
                if cursor.fetchone():
                    rm_code = f"{rm_code}-{random.randint(1000,9999)}"
                
                cursor.execute("""
                    INSERT INTO products (product_id, product_code, product_name, description, category_id,
                        unit_of_measure, standard_cost, list_price, status, product_type, finished_good_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    rm_id,
                    rm_code,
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
    print(f"\n✅ Created {created_count} new finished products")
    if skipped_count > 0:
        print(f"⏭️  Skipped {skipped_count} products (already exist)")
    return finished_product_ids

def main():
    print("🔄 Adding More Products to Manufacturing ERP")
    print("=" * 60)
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        print("✅ Connected to database")
        
        cursor = conn.cursor()
        
        # Get current counts
        cursor.execute("SELECT COUNT(*) FROM products WHERE product_type = 'Finished Product'")
        fp_before = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM products WHERE product_type = 'Raw Material'")
        rm_before = cursor.fetchone()[0]
        
        print(f"\n📊 Current counts:")
        print(f"  • Finished Products: {fp_before}")
        print(f"  • Raw Materials: {rm_before}")
        
        # Create additional products
        finished_product_ids = create_finished_products(cursor, conn)
        
        # Get new counts
        cursor.execute("SELECT COUNT(*) FROM products WHERE product_type = 'Finished Product'")
        fp_after = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM products WHERE product_type = 'Raw Material'")
        rm_after = cursor.fetchone()[0]
        
        print("\n" + "=" * 60)
        print("📊 SUMMARY:")
        print(f"  • Finished Products: {fp_before} → {fp_after} (+{fp_after - fp_before})")
        print(f"  • Raw Materials: {rm_before} → {rm_after} (+{rm_after - rm_before})")
        print(f"  • Total Products: {fp_after + rm_after}")
        print("=" * 60)
        
        conn.close()
        print("\n✅ Product addition complete!")
        print("\n💡 You can run this script multiple times - it will skip existing products.")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

