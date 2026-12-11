#!/usr/bin/env python3
"""
Generate sales data (customers, sales orders, sales invoices) for finished products.
This integrates with the existing procurement data.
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
# Get database connection from environment or use defaults
DATABASE_URL = os.getenv('DATABASE_URL', '')
if DATABASE_URL:
    # Parse DATABASE_URL if provided
    import re
    match = re.match(r'postgresql://([^:]+):([^@]+)@([^:]+):(\d+)/(.+)', DATABASE_URL)
    if match:
        DB_CONFIG = {
            'host': match.group(3),
            'port': int(match.group(4)),
            'user': match.group(1),
            'password': match.group(2),
            'database': match.group(5)
        }
    else:
        # Fallback to default config
        DB_CONFIG = {
            'host': 'postgres',  # Docker service name
            'port': 5432,
            'user': 'procurement_user',
            'password': 'procurement_pass',
            'database': 'procurement_db'
        }
else:
    # Default config - try Docker service name first, then localhost
    DB_CONFIG = {
        'host': os.getenv('DB_HOST', 'postgres'),  # Use 'postgres' for Docker, 'localhost' for local
        'port': int(os.getenv('DB_PORT', '5432')),  # Use 5432 for Docker, 5434 for local
        'database': 'procurement_db',
        'user': 'procurement_user',
        'password': 'procurement_pass'
    }

# Customer company names
CUSTOMER_COMPANY_NAMES = [
    "Tech Retail Corp", "Electronics Plus", "Office Solutions Inc", "Business Equipment Co",
    "Corporate Supplies Ltd", "Professional Gear", "Enterprise Tech", "Modern Office Solutions",
    "Digital Workspace", "Smart Business Tools", "Premium Office", "Workplace Essentials",
    "Corporate Essentials", "Business Pro", "Office Depot Plus", "Tech Warehouse",
    "Equipment Central", "Supply Chain Pro", "Business Solutions", "Office Max Pro"
] * 500

CUSTOMER_TYPES = ["Retail", "Wholesale", "B2B", "OEM"]
PAYMENT_TERMS = ["Net 30", "Net 60", "Due on Receipt", "Net 15"]
SALES_ORDER_STATUSES = ["Pending", "Confirmed", "Shipped", "Delivered", "Cancelled"]
SALES_INVOICE_STATUSES = ["Draft", "Sent", "Paid", "Overdue", "Cancelled"]
PAYMENT_METHODS = ["Check", "Wire Transfer", "ACH", "Credit Card"]

def generate_customers(count=5000):
    """Generate customer data"""
    customers = []
    for i in range(count):
        customer_code = f"CUST{str(i+1).zfill(6)}"
        company_name = random.choice(CUSTOMER_COMPANY_NAMES) + f" {random.choice(['Inc', 'LLC', 'Ltd', 'Corp', 'Co'])}"
        city = random.choice(["New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia",
                              "San Antonio", "San Diego", "Dallas", "San Jose", "Austin", "Jacksonville"])
        state = random.choice(["NY", "CA", "IL", "TX", "AZ", "PA", "FL", "OH", "NC", "GA"])
        
        customers.append((
            str(uuid.uuid4()),
            customer_code,
            company_name,
            f"Contact {i+1}",
            f"contact{i}@{company_name.lower().replace(' ', '')}.com",
            f"+1-{random.randint(200,999)}-{random.randint(100,999)}-{random.randint(1000,9999)}",
            f"{random.randint(100,9999)} Main St",
            f"Suite {random.randint(100,999)}",
            city,
            state,
            "USA",
            random.choice(CUSTOMER_TYPES),
            round(random.uniform(10000, 500000), 2),
            random.choice(PAYMENT_TERMS),
            random.choice(["Active", "Active", "Active", "Inactive"]),
            datetime.now() - timedelta(days=random.randint(0, 1825))
        ))
    return customers

def generate_sales_orders(count=5000, customer_ids=None, employee_ids=None, finished_product_ids=None):
    """Generate sales orders for finished products only"""
    sales_orders = []
    
    for i in range(count):
        order_date = datetime.now().date() - timedelta(days=random.randint(0, 1825))  # 5 years
        order_year = order_date.year
        so_number = f"SO-{order_year}-{str(i+1).zfill(6)}"
        
        required_date = order_date + timedelta(days=random.randint(7, 30))
        shipped_date = None
        if random.random() > 0.3:  # 70% shipped
            shipped_date = order_date + timedelta(days=random.randint(1, 14))
        
        status_weights = ["Pending", "Confirmed", "Shipped", "Shipped", "Shipped", "Delivered", "Delivered", "Cancelled"]
        status = random.choice(status_weights)
        
        subtotal = round(random.uniform(500, 50000), 2)
        discount = round(subtotal * random.uniform(0, 0.15), 2)
        tax = round((subtotal - discount) * random.uniform(0.05, 0.15), 2)
        shipping = round(random.uniform(0, 500), 2)
        grand_total = subtotal - discount + tax + shipping
        
        sales_orders.append((
            str(uuid.uuid4()),
            so_number,
            random.choice(customer_ids) if customer_ids else None,
            order_date,
            required_date,
            shipped_date,
            status,
            random.choice(employee_ids) if employee_ids else None,
            subtotal,
            discount,
            tax,
            shipping,
            grand_total,
            "USD",
            order_date
        ))
    return sales_orders

def generate_sales_order_items(count=5000, so_ids=None, finished_product_ids=None):
    """Generate sales order items (only finished products)"""
    items = []
    
    for i in range(count):
        so_id = random.choice(so_ids) if so_ids else None
        product_id = random.choice(finished_product_ids) if finished_product_ids else None
        
        quantity = random.randint(1, 50)
        unit_price = round(random.uniform(50, 2000), 2)
        discount_percent = round(random.uniform(0, 20), 2)
        line_total = round(quantity * unit_price * (1 - discount_percent / 100), 2)
        
        status_weights = ["Pending", "Pending", "Allocated", "Allocated", "Shipped", "Shipped"]
        status = random.choice(status_weights)
        
        items.append((
            str(uuid.uuid4()),
            so_id,
            product_id,
            quantity,
            unit_price,
            discount_percent,
            line_total,
            status,
            datetime.now() - timedelta(days=random.randint(0, 1825))
        ))
    return items

def generate_sales_invoices(count=5000, customer_ids=None, so_ids=None):
    """Generate sales invoices"""
    invoices = []
    
    for i in range(count):
        invoice_date = datetime.now().date() - timedelta(days=random.randint(0, 1825))  # 5 years
        inv_year = invoice_date.year
        invoice_number = f"SI-{inv_year}-{str(i+1).zfill(6)}"
        
        due_date = invoice_date + timedelta(days=random.randint(15, 60))
        
        total_amount = round(random.uniform(500, 50000), 2)
        
        status_weights = ["Paid", "Paid", "Paid", "Sent", "Sent", "Overdue"]
        status = random.choice(status_weights)
        
        amount_paid = 0
        payment_method = None
        if status == "Paid":
            amount_paid = total_amount
            payment_method = random.choice(PAYMENT_METHODS)
        elif status == "Overdue":
            amount_paid = round(total_amount * random.uniform(0, 0.5), 2)  # Partial payment
        
        invoices.append((
            str(uuid.uuid4()),
            invoice_number,
            random.choice(customer_ids) if customer_ids else None,
            random.choice(so_ids) if so_ids and random.random() > 0.2 else None,
            invoice_date,
            due_date,
            total_amount,
            amount_paid,
            status,
            payment_method,
            invoice_date
        ))
    return invoices

def generate_sales_invoice_items(count=5000, invoice_ids=None, so_item_ids=None, product_ids=None):
    """Generate sales invoice items"""
    items = []
    
    for i in range(count):
        items.append((
            str(uuid.uuid4()),
            random.choice(invoice_ids) if invoice_ids else None,
            random.choice(so_item_ids) if so_item_ids and random.random() > 0.3 else None,
            random.choice(product_ids) if product_ids else None,
            random.randint(1, 50),
            round(random.uniform(50, 2000), 2),
            round(random.uniform(50, 50000), 2),
            datetime.now() - timedelta(days=random.randint(0, 1825)),
            datetime.now()
        ))
    return items

def insert_data(conn, table_name, columns, data, batch_size=1000):
    """Insert data in batches"""
    cursor = conn.cursor()
    columns_str = ','.join(columns)
    
    total = len(data)
    for i in range(0, total, batch_size):
        batch = data[i:i+batch_size]
        # Convert UUIDs to strings for psycopg2 compatibility
        batch_converted = []
        for row in batch:
            converted_row = []
            for val in row:
                if isinstance(val, uuid.UUID):
                    converted_row.append(str(val))
                else:
                    converted_row.append(val)
            batch_converted.append(tuple(converted_row))
        
        # Use execute_values with proper template
        template = f"INSERT INTO {table_name} ({columns_str}) VALUES %s"
        execute_values(cursor, template, batch_converted, template=None, page_size=batch_size)
        conn.commit()
        print(f"  Inserted {min(i+batch_size, total)}/{total} rows into {table_name}")

def main():
    print("🛒 Generating sales data...")
    print("=" * 60)
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        print("✅ Connected to database")
        
        cursor = conn.cursor()
        
        # Get existing IDs
        print("\n📋 Fetching existing data...")
        cursor.execute("SELECT customer_id FROM customers LIMIT 5000")
        existing_customer_ids = [row[0] for row in cursor.fetchall()]
        
        cursor.execute("SELECT employee_id FROM employees WHERE job_title ILIKE '%sales%' OR job_title ILIKE '%manager%' LIMIT 1000")
        sales_rep_ids = [row[0] for row in cursor.fetchall()]
        if not sales_rep_ids:
            cursor.execute("SELECT employee_id FROM employees LIMIT 1000")
            sales_rep_ids = [row[0] for row in cursor.fetchall()]
        
        # Get finished products only
        cursor.execute("SELECT product_id FROM products WHERE product_type = 'Finished Product' LIMIT 1000")
        finished_product_ids = [row[0] for row in cursor.fetchall()]
        
        if not finished_product_ids:
            print("⚠️  No finished products found! Please run update_products_for_manufacturing.py first.")
            return
        
        print(f"  Customers: {len(existing_customer_ids)}")
        print(f"  Sales Reps: {len(sales_rep_ids)}")
        print(f"  Finished Products: {len(finished_product_ids)}")
        
        # Generate customers if needed
        if len(existing_customer_ids) < 1000:
            print("\n👥 Generating customers...")
            customers = generate_customers(5000)
            insert_data(conn, "customers",
                       ["customer_id", "customer_code", "company_name", "contact_name", "email", "phone",
                        "billing_address", "shipping_address", "city", "state", "country",
                        "customer_type", "credit_limit", "payment_terms", "status", "created_at"],
                       customers)
            cursor.execute("SELECT customer_id FROM customers LIMIT 5000")
            existing_customer_ids = [row[0] for row in cursor.fetchall()]
        
        # Generate sales orders
        print("\n📦 Generating sales orders...")
        sales_orders = generate_sales_orders(5000, existing_customer_ids, sales_rep_ids, finished_product_ids)
        insert_data(conn, "sales_orders",
                   ["so_id", "so_number", "customer_id", "order_date", "required_date", "shipped_date",
                    "status", "sales_rep_id", "total_amount", "discount_amount", "tax_amount",
                    "shipping_cost", "grand_total", "currency", "created_at"],
                   sales_orders)
        
        cursor.execute("SELECT so_id FROM sales_orders LIMIT 5000")
        so_ids = [row[0] for row in cursor.fetchall()]
        
        # Generate sales order items
        print("\n📋 Generating sales order items...")
        sales_order_items = generate_sales_order_items(5000, so_ids, finished_product_ids)
        insert_data(conn, "sales_order_items",
                   ["so_item_id", "so_id", "product_id", "quantity", "unit_price", "discount_percent",
                    "line_total", "status", "created_at"],
                   sales_order_items)
        
        cursor.execute("SELECT so_item_id FROM sales_order_items LIMIT 5000")
        so_item_ids = [row[0] for row in cursor.fetchall()]
        
        # Generate sales invoices
        print("\n🧾 Generating sales invoices...")
        sales_invoices = generate_sales_invoices(5000, existing_customer_ids, so_ids)
        insert_data(conn, "sales_invoices",
                   ["sales_invoice_id", "invoice_number", "customer_id", "so_id", "invoice_date",
                    "due_date", "total_amount", "amount_paid", "status", "payment_method",
                    "created_at"],
                   sales_invoices)
        
        cursor.execute("SELECT sales_invoice_id FROM sales_invoices LIMIT 5000")
        invoice_ids = [row[0] for row in cursor.fetchall()]
        
        # Generate sales invoice items
        print("\n📄 Generating sales invoice items...")
        sales_invoice_items = generate_sales_invoice_items(5000, invoice_ids, so_item_ids, finished_product_ids)
        insert_data(conn, "sales_invoice_items",
                   ["sales_invoice_item_id", "sales_invoice_id", "so_item_id", "product_id",
                    "quantity", "unit_price", "line_total"],
                   sales_invoice_items)
        
        # Summary
        print("\n" + "=" * 60)
        print("📊 SUMMARY:")
        cursor.execute("SELECT COUNT(*) FROM customers")
        print(f"  • Customers: {cursor.fetchone()[0]:,}")
        cursor.execute("SELECT COUNT(*) FROM sales_orders")
        print(f"  • Sales Orders: {cursor.fetchone()[0]:,}")
        cursor.execute("SELECT COUNT(*) FROM sales_order_items")
        print(f"  • Sales Order Items: {cursor.fetchone()[0]:,}")
        cursor.execute("SELECT COUNT(*) FROM sales_invoices")
        print(f"  • Sales Invoices: {cursor.fetchone()[0]:,}")
        cursor.execute("SELECT COUNT(*) FROM sales_invoice_items")
        print(f"  • Sales Invoice Items: {cursor.fetchone()[0]:,}")
        print("=" * 60)
        
        conn.close()
        print("\n✅ Sales data generation complete!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

