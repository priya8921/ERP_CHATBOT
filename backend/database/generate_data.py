"""
Generate realistic sample data for procurement database.
Each table will have approximately 5,000 rows.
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

# Import realistic supplier names
try:
    from supplier_names import ALL_SUPPLIER_NAMES, get_supplier_name
except ImportError:
    # Fallback if supplier_names module not available
    ALL_SUPPLIER_NAMES = [
        "Global Tech Solutions", "Advanced Manufacturing Corp", "Industrial Supplies Inc",
        "Professional Services Group", "Quality Materials Ltd", "Enterprise Solutions Co",
        "Premier Distribution", "Strategic Partners LLC", "Innovation Systems",
        "Reliable Equipment Co", "Modern Logistics Inc", "Premium Components Ltd"
    ] * 800
    def get_supplier_name(index):
        return ALL_SUPPLIER_NAMES[index % len(ALL_SUPPLIER_NAMES)] if ALL_SUPPLIER_NAMES else f"Supplier {index + 1}"

CITIES = ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia",
          "San Antonio", "San Diego", "Dallas", "San Jose", "Austin", "Jacksonville",
          "Fort Worth", "Columbus", "Charlotte", "San Francisco", "Indianapolis",
          "Seattle", "Denver", "Boston", "Washington", "El Paso", "Nashville",
          "Detroit", "Oklahoma City", "Portland", "Las Vegas", "Memphis", "Louisville"]

STATES = ["NY", "CA", "IL", "TX", "AZ", "PA", "FL", "OH", "NC", "GA", "MI", "WA",
          "CO", "MA", "TN", "IN", "OR", "NV", "KY", "AL", "SC", "LA", "OK", "UT"]

COUNTRIES = ["USA", "Canada", "Mexico", "UK", "Germany", "France", "China", "Japan",
             "India", "Brazil", "Australia", "South Korea", "Italy", "Spain"]

# Import new category structure and product names
try:
    from category_structure import generate_category_hierarchy, get_all_parent_categories
    from product_names import (
        get_products_for_category, get_all_products_for_parent,
        get_random_product_for_category, get_all_categories_with_products
    )
    USE_NEW_CATEGORIES = True
except ImportError:
    USE_NEW_CATEGORIES = False
    PRODUCT_CATEGORIES = [
        "Office Supplies", "IT Equipment", "Furniture", "Electronics", "Raw Materials",
        "Packaging", "Tools & Equipment", "Safety Equipment", "Cleaning Supplies",
        "Medical Supplies", "Food & Beverages", "Automotive Parts", "Construction Materials",
        "Textiles", "Chemicals", "Energy & Utilities", "Software Licenses", "Services"
    ]
    PRODUCT_NAMES = [
        "Laptop Computer", "Office Chair", "Printer Paper", "Desk Lamp", "Monitor",
        "Keyboard", "Mouse", "Headset", "Webcam", "USB Drive", "Hard Drive",
        "Network Cable", "Router", "Switch", "Server Rack", "Power Supply",
        "Battery Pack", "Charging Cable", "Adapter", "Extension Cord"
    ] * 500

DEPARTMENT_NAMES = [
    "IT Department", "Human Resources", "Finance", "Operations", "Sales",
    "Marketing", "Procurement", "Legal", "Engineering", "Quality Assurance",
    "Customer Service", "Research & Development", "Manufacturing", "Logistics",
    "Facilities Management", "Security", "Compliance", "Training", "Administration"
]

JOB_TITLES = [
    "Manager", "Director", "Analyst", "Specialist", "Coordinator", "Supervisor",
    "Engineer", "Consultant", "Administrator", "Assistant", "Executive",
    "Representative", "Technician", "Developer", "Designer"
]

FIRST_NAMES = [
    "James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda",
    "William", "Elizabeth", "David", "Barbara", "Richard", "Susan", "Joseph",
    "Jessica", "Thomas", "Sarah", "Charles", "Karen", "Christopher", "Nancy",
    "Daniel", "Lisa", "Matthew", "Betty", "Anthony", "Margaret", "Mark", "Sandra"
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Wilson", "Anderson", "Thomas",
    "Taylor", "Moore", "Jackson", "Martin", "Lee", "Thompson", "White", "Harris",
    "Clark", "Lewis", "Robinson", "Walker", "Young", "Allen", "King"
]

# Sales data constants
CUSTOMER_COMPANY_NAMES = [
    "Tech Retail Corp", "Electronics Plus", "Office Solutions Inc", "Business Equipment Co",
    "Corporate Supplies Ltd", "Professional Gear", "Enterprise Tech", "Modern Office Solutions",
    "Digital Workspace", "Smart Business Tools", "Premium Office", "Workplace Essentials",
    "Corporate Essentials", "Business Pro", "Office Depot Plus", "Tech Warehouse",
    "Equipment Central", "Supply Chain Pro", "Business Solutions", "Office Max Pro"
] * 500

CUSTOMER_TYPES = ["Retail", "Wholesale", "B2B", "OEM"]
SALES_ORDER_STATUSES = ["Pending", "Confirmed", "Shipped", "Delivered", "Cancelled"]
SALES_INVOICE_STATUSES = ["Draft", "Sent", "Paid", "Overdue", "Cancelled"]
PAYMENT_METHODS = ["Check", "Wire Transfer", "ACH", "Credit Card"]

def generate_suppliers(count=5000):
    """Generate supplier data with realistic company names"""
    suppliers = []
    for i in range(count):
        supplier_code = f"SUP{str(i+1).zfill(6)}"
        # Use realistic supplier names
        company_name = get_supplier_name(i)
        # Add business suffix if not already present
        if not any(suffix in company_name for suffix in ['Inc', 'LLC', 'Ltd', 'Corp', 'Co', 'Group', 'Corporation']):
            if random.random() > 0.3:  # 70% chance to add suffix
                company_name += f" {random.choice(['Inc', 'LLC', 'Ltd', 'Corp', 'Co'])}"
        city = random.choice(CITIES)
        state = random.choice(STATES)
        country = random.choice(COUNTRIES)
        
        suppliers.append((
            uuid.uuid4(),
            supplier_code,
            company_name,
            f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
            f"contact{i}@{company_name.lower().replace(' ', '')}.com",
            f"+1-{random.randint(200,999)}-{random.randint(100,999)}-{random.randint(1000,9999)}",
            city,
            state,
            country,
            random.choice(["Manufacturer", "Distributor", "Service Provider", "Retailer"]),
            random.choice(["Active", "Active", "Active", "Inactive"]),  # 75% active
            round(random.uniform(10000, 1000000), 2),
            random.choice(["Net 30", "Net 60", "Due on Receipt", "Net 15"]),
            round(random.uniform(3.0, 5.0), 2),
            datetime.now() - timedelta(days=random.randint(0, 3650))
        ))
    return suppliers

def generate_categories(count=None):
    """Generate category data with hierarchy using new category structure"""
    if USE_NEW_CATEGORIES:
        # Use new hierarchical category structure
        category_hierarchy = generate_category_hierarchy()
        # Return as list of tuples matching old format: (category_id, category_code, category_name, parent_category_id, description)
        return category_hierarchy
    else:
        # Fallback to old method
        categories = []
        parent_categories = []
        
        # Create top-level categories
        for i, cat_name in enumerate(PRODUCT_CATEGORIES):
            cat_id = uuid.uuid4()
            parent_categories.append(cat_id)
            categories.append((
                cat_id,
                f"CAT{str(i+1).zfill(4)}",
                cat_name,
                None,
                f"Category for {cat_name}"
            ))
        
        # Create subcategories
        if count:
            remaining = count - len(PRODUCT_CATEGORIES)
            for i in range(remaining):
                parent_id = random.choice(parent_categories) if parent_categories else None
                subcat_name = f"Subcategory {i+1}"
                categories.append((
                    uuid.uuid4(),
                    f"CAT{str(len(PRODUCT_CATEGORIES)+i+1).zfill(4)}",
                    subcat_name,
                    parent_id,
                    f"Subcategory description {i+1}"
                ))
        
        return categories[:count] if count else categories

def generate_products(count=5000, category_map=None):
    """
    Generate product data with realistic names matching categories.
    
    Args:
        count: Number of products to generate
        category_map: Dict mapping category names to category_ids
    """
    products = []
    
    if USE_NEW_CATEGORIES and category_map:
        # Use realistic product names from product_names.py
        all_category_products = get_all_categories_with_products()
        
        for i in range(count):
            product_code = f"PRD{str(i+1).zfill(6)}"
            
            # Select a random category that has products
            parent_category, subcategory = random.choice(all_category_products)
            
            # Get a product name for this category
            product_name = get_random_product_for_category(parent_category, subcategory)
            
            # Add variation to product name to create uniqueness
            if random.random() > 0.7:  # 30% chance to add variation
                variations = ["Pro", "Elite", "Standard", "Premium", "Basic", "Plus", "Advanced"]
                product_name = f"{product_name} - {random.choice(variations)}"
            
            # Get category_id from map
            category_id = None
            # Try to find category by subcategory name first, then parent
            for cat_name, cat_id in category_map.items():
                if subcategory.lower() in cat_name.lower() or parent_category.lower() in cat_name.lower():
                    category_id = cat_id
                    break
            
            # If not found, pick a random category
            if not category_id and category_map:
                category_id = random.choice(list(category_map.values()))
            
            # Determine unit of measure and pricing based on category
            unit_of_measure = "EA"  # Default
            price_range = (10, 1000)  # Default price range
            
            category_lower = (parent_category + " " + subcategory).lower()
            if "software" in category_lower or "license" in category_lower or "service" in category_lower:
                unit_of_measure = "LIC"
                price_range = (100, 10000)
            elif "furniture" in category_lower:
                unit_of_measure = "EA"
                price_range = (200, 5000)
            elif "equipment" in category_lower or "machine" in category_lower:
                unit_of_measure = "EA"
                price_range = (500, 50000)
            elif "material" in category_lower or "raw" in category_lower:
                unit_of_measure = random.choice(["KG", "L", "M", "TON"])
                price_range = (5, 500)
            elif "paper" in category_lower or "supplies" in category_lower:
                unit_of_measure = random.choice(["BOX", "PK", "EA"])
                price_range = (5, 200)
            
            standard_cost = round(random.uniform(*price_range), 2)
            list_price = round(standard_cost * random.uniform(1.1, 1.5), 2)  # 10-50% markup
            
            products.append((
                uuid.uuid4(),
                product_code,
                product_name,
                f"High-quality {product_name.lower()} for professional use. Suitable for {subcategory.lower()} applications.",
                category_id,
                unit_of_measure,
                standard_cost,
                list_price,
                random.choice(["Active", "Active", "Active", "Discontinued"]),
                datetime.now() - timedelta(days=random.randint(0, 1825)),
                random.choice(["Raw Material", "Finished Product"]),
                None  # finished_good_id - will be set later if needed
            ))
    else:
        # Fallback to old method
        for i in range(count):
            product_code = f"PRD{str(i+1).zfill(6)}"
            product_name = random.choice(PRODUCT_NAMES) + f" {random.choice(['Pro', 'Elite', 'Standard', 'Premium', 'Basic'])}"
            
            products.append((
                uuid.uuid4(),
                product_code,
                product_name,
                f"Description for {product_name}",
                None,  # category_id - will be set later
                random.choice(["EA", "KG", "L", "M", "BOX", "PAL", "UNIT"]),
                round(random.uniform(10, 1000), 2),
                round(random.uniform(15, 1500), 2),
                random.randint(10, 500),
                random.randint(50, 1000),
                round(random.uniform(0.1, 50), 3),
                f"{random.randint(10,100)}x{random.randint(10,100)}x{random.randint(5,50)}cm",
                random.choice(["Active", "Active", "Active", "Discontinued"]),
                datetime.now() - timedelta(days=random.randint(0, 1825)),
                datetime.now()
            ))
    
    return products

def generate_departments(count=5000):
    """Generate department data"""
    departments = []
    base_depts = DEPARTMENT_NAMES.copy()
    
    for i in range(count):
        if i < len(base_depts):
            dept_name = base_depts[i]
        else:
            dept_name = f"Department {i+1}"
        
        departments.append((
            uuid.uuid4(),
            f"DEPT{str(i+1).zfill(4)}",
            dept_name,
            f"CC{random.randint(1000,9999)}",
            f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
            round(random.uniform(50000, 5000000), 2)
        ))
    return departments

def generate_employees(count=5000, department_ids=None):
    """Generate employee data"""
    employees = []
    manager_ids = []
    
    for i in range(count):
        emp_id = uuid.uuid4()
        if i < 100:  # First 100 are managers
            manager_ids.append(emp_id)
        
        first_name = random.choice(FIRST_NAMES)
        last_name = random.choice(LAST_NAMES)
        email = f"{first_name.lower()}.{last_name.lower()}{i}@company.com"
        
        employees.append((
            emp_id,
            f"EMP{str(i+1).zfill(6)}",
            first_name,
            last_name,
            email,
            random.choice(department_ids) if department_ids else None,
            f"{random.choice(JOB_TITLES)}",
            random.choice(["Active", "Active", "Active", "Inactive"]),
            datetime.now() - timedelta(days=random.randint(0, 3650))
        ))
    return employees

def generate_purchase_orders(count=5000, supplier_ids=None, department_ids=None, employee_ids=None):
    """Generate purchase order data - 5 years of data"""
    pos = []
    
    for i in range(count):
        order_date = datetime.now().date() - timedelta(days=random.randint(0, 1825))  # 5 years
        order_year = order_date.year  # Use actual order date year
        po_number = f"PO-{order_year}-{str(i+1).zfill(6)}"
        expected_delivery = order_date + timedelta(days=random.randint(7, 60))
        
        status_weights = ["Approved", "Sent", "Partially Received", "Received", "Received", "Received", "Closed", "Closed"]
        status = random.choice(status_weights)
        
        actual_delivery = None
        if status in ["Received", "Closed", "Partially Received"]:
            actual_delivery = expected_delivery + timedelta(days=random.randint(-5, 10))
        
        subtotal = round(random.uniform(100, 50000), 2)
        tax = round(subtotal * random.uniform(0.05, 0.15), 2)
        shipping = round(random.uniform(0, 500), 2)
        total = subtotal + tax + shipping
        
        pos.append((
            uuid.uuid4(),
            po_number,
            random.choice(supplier_ids) if supplier_ids else None,
            random.choice(department_ids) if department_ids else None,
            random.choice(employee_ids) if employee_ids else None,
            order_date,
            expected_delivery,
            status,
            total  # total_amount
        ))
    return pos

def generate_po_items(count=5000, po_ids=None, product_ids=None):
    """Generate purchase order items"""
    items = []
    
    for i in range(count):
        po_id = random.choice(po_ids) if po_ids else None
        quantity = random.randint(1, 100)
        unit_price = round(random.uniform(10, 1000), 2)
        discount = round(random.uniform(0, 20), 2)
        tax = round(random.uniform(5, 15), 2)
        line_total = round(quantity * unit_price * (1 - discount/100) * (1 + tax/100), 2)
        
        qty_received = random.randint(0, quantity) if random.random() > 0.3 else 0
        
        items.append((
            uuid.uuid4(),
            po_id,
            random.choice(product_ids) if product_ids else None,
            quantity,
            unit_price,
            line_total
        ))
    return items

def generate_invoices(count=5000, supplier_ids=None, po_ids=None):
    """Generate invoice data - 5 years of data"""
    invoices = []
    
    for i in range(count):
        invoice_date = datetime.now().date() - timedelta(days=random.randint(0, 1825))  # 5 years
        inv_year = invoice_date.year  # Use actual invoice date year
        invoice_number = f"INV-{inv_year}-{str(i+1).zfill(6)}"
        due_date = invoice_date + timedelta(days=random.randint(15, 60))
        
        subtotal = round(random.uniform(100, 50000), 2)
        tax = round(subtotal * random.uniform(0.05, 0.15), 2)
        shipping = round(random.uniform(0, 500), 2)
        discount = round(random.uniform(0, subtotal * 0.1), 2)
        total = subtotal + tax + shipping - discount
        
        status_weights = ["Paid", "Paid", "Paid", "Partially Paid", "Pending", "Pending", "Overdue"]
        status = random.choice(status_weights)
        
        amount_paid = 0
        if status == "Paid":
            amount_paid = total
        elif status == "Partially Paid":
            amount_paid = round(total * random.uniform(0.3, 0.9), 2)
        
        payment_date = None
        if amount_paid > 0:
            payment_date = invoice_date + timedelta(days=random.randint(1, 45))
        
        invoices.append((
            uuid.uuid4(),
            invoice_number,
            random.choice(supplier_ids) if supplier_ids else None,
            random.choice(po_ids) if po_ids and random.random() > 0.2 else None,
            invoice_date,
            due_date,
            payment_date,
            subtotal,
            tax,
            shipping,
            discount,
            total,
            amount_paid,
            "USD",
            status,
            random.choice(["Check", "Wire Transfer", "ACH", "Credit Card"]) if amount_paid > 0 else None,
            f"REF-{random.randint(100000,999999)}" if amount_paid > 0 else None,
            f"Notes for invoice {invoice_number}",
            invoice_date,  # Use the actual invoice_date for created_at
            datetime.now()
        ))
    return invoices

def generate_invoice_items(count=5000, invoice_ids=None, po_item_ids=None, product_ids=None):
    """Generate invoice items"""
    items = []
    
    for i in range(count):
        items.append((
            uuid.uuid4(),
            random.choice(invoice_ids) if invoice_ids else None,
            random.choice(po_item_ids) if po_item_ids and random.random() > 0.3 else None,
            random.choice(product_ids) if product_ids else None,
            (i % 5) + 1,  # line_number
            f"Item description {i+1}",
            random.randint(1, 50),
            round(random.uniform(10, 1000), 2),
            round(random.uniform(0, 15), 2),
            round(random.uniform(5, 15), 2),
            round(random.uniform(50, 50000), 2)
        ))
    return items

def generate_contracts(count=5000, supplier_ids=None, employee_ids=None):
    """Generate contract data - 5 years of data"""
    contracts = []
    
    for i in range(count):
        start_date = datetime.now().date() - timedelta(days=random.randint(0, 1825))  # 5 years
        contract_year = start_date.year  # Use actual start date year
        contract_number = f"CNT-{contract_year}-{str(i+1).zfill(6)}"
        end_date = start_date + timedelta(days=random.randint(180, 1095))
        
        status_weights = ["Active", "Active", "Active", "Expired", "Terminated"]
        status = random.choice(status_weights)
        
        contracts.append((
            uuid.uuid4(),
            contract_number,
            random.choice(supplier_ids) if supplier_ids else None,
            random.choice(["Service", "Goods", "Mixed", "Framework"]),
            start_date,
            end_date,
            end_date + timedelta(days=30) if random.random() > 0.5 else None,
            round(random.uniform(10000, 1000000), 2),
            "USD",
            status,
            random.choice(["Net 30", "Net 60", "Due on Receipt"]),
            random.choice([True, False]),
            random.choice(employee_ids) if employee_ids else None,
            f"Contract description for {contract_number}",
            f"Terms and conditions for contract {contract_number}",
            start_date,  # Use the actual start_date for created_at
            datetime.now()
        ))
    return contracts

def generate_customers(count=5000):
    """Generate customer data"""
    customers = []
    for i in range(count):
        customer_code = f"CUST{str(i+1).zfill(6)}"
        company_name = random.choice(CUSTOMER_COMPANY_NAMES) + f" {random.choice(['Inc', 'LLC', 'Ltd', 'Corp', 'Co'])}"
        city = random.choice(CITIES)
        state = random.choice(STATES)
        
        customers.append((
            uuid.uuid4(),
            customer_code,
            company_name,
            f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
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
        
        total_amount = round(random.uniform(500, 50000), 2)  # Base amount (column name is total_amount)
        discount = round(total_amount * random.uniform(0, 0.15), 2)
        tax = round((total_amount - discount) * random.uniform(0.05, 0.15), 2)
        shipping = round(random.uniform(0, 500), 2)
        grand_total = total_amount - discount + tax + shipping
        
        sales_orders.append((
            uuid.uuid4(),
            so_number,
            random.choice(customer_ids) if customer_ids else None,
            order_date,
            required_date,
            shipped_date,
            status,
            random.choice(employee_ids) if employee_ids else None,
            total_amount,  # Maps to total_amount column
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
            uuid.uuid4(),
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
            uuid.uuid4(),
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
            uuid.uuid4(),
            random.choice(invoice_ids) if invoice_ids else None,
            random.choice(so_item_ids) if so_item_ids and random.random() > 0.3 else None,
            random.choice(product_ids) if product_ids else None,
            random.randint(1, 50),
            round(random.uniform(50, 2000), 2),
            round(random.uniform(50, 50000), 2)
        ))
    return items

def insert_data(conn, table_name, columns, data, batch_size=1000):
    """Insert data in batches"""
    cursor = conn.cursor()
    columns_str = ','.join(columns)
    placeholders = ','.join(['%s'] * len(columns))
    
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
        # Template should be: "INSERT INTO table (cols) VALUES %s"
        # execute_values will handle the actual VALUES expansion
        template = f"INSERT INTO {table_name} ({columns_str}) VALUES %s"
        execute_values(cursor, template, batch_converted, template=None, page_size=batch_size)
        conn.commit()
        print(f"  Inserted {min(i+batch_size, total)}/{total} rows into {table_name}")

def main():
    print("Connecting to database...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        print("Connected successfully!")
        
        cursor = conn.cursor()
        
        # TRUNCATE all tables first (in reverse dependency order to avoid FK violations)
        print("\n⚠️  Clearing existing data...")
        print("TRUNCATE statements will clear all existing data before inserting new data.")
        cursor.execute("TRUNCATE TABLE sales_invoice_items CASCADE;")
        cursor.execute("TRUNCATE TABLE sales_invoices CASCADE;")
        cursor.execute("TRUNCATE TABLE sales_order_items CASCADE;")
        cursor.execute("TRUNCATE TABLE sales_orders CASCADE;")
        cursor.execute("TRUNCATE TABLE customers CASCADE;")
        cursor.execute("TRUNCATE TABLE invoice_items CASCADE;")
        cursor.execute("TRUNCATE TABLE invoices CASCADE;")
        cursor.execute("TRUNCATE TABLE purchase_order_items CASCADE;")
        cursor.execute("TRUNCATE TABLE purchase_orders CASCADE;")
        cursor.execute("TRUNCATE TABLE contracts CASCADE;")
        cursor.execute("TRUNCATE TABLE employees CASCADE;")
        cursor.execute("TRUNCATE TABLE products CASCADE;")
        cursor.execute("TRUNCATE TABLE categories CASCADE;")
        cursor.execute("TRUNCATE TABLE departments CASCADE;")
        cursor.execute("TRUNCATE TABLE suppliers CASCADE;")
        conn.commit()
        print("✅ All existing data cleared!")
        
        # Generate and insert BASE DATA first (in dependency order)
        print("\n📦 Generating and inserting base data...")
        
        # 1. Suppliers (no dependencies)
        print("\n1. Inserting suppliers...")
        suppliers = generate_suppliers(5000)
        insert_data(conn, "suppliers",
                   ["supplier_id", "supplier_code", "company_name", "contact_name", "email", "phone",
                    "city", "state", "country", "supplier_type", "status", "credit_limit",
                    "payment_terms", "rating", "created_at"], suppliers)
        
        # 2. Categories (no dependencies)
        print("\n2. Inserting categories...")
        categories = generate_categories()  # New structure doesn't need count
        insert_data(conn, "categories",
                   ["category_id", "category_code", "category_name", "parent_category_id", "description"], categories)
        
        # Create category map (category_name -> category_id) for product generation
        print("  Creating category map...")
        cursor.execute("SELECT category_id, category_name FROM categories")
        category_map = {row[1]: row[0] for row in cursor.fetchall()}
        print(f"  Created map for {len(category_map)} categories")
        
        # 3. Departments (no dependencies)
        print("\n3. Inserting departments...")
        departments = generate_departments(5000)
        insert_data(conn, "departments",
                   ["department_id", "department_code", "department_name", "cost_center", "manager_name",
                    "budget_allocated"], departments)
        
        # 4. Products (depends on categories - uses category_map)
        print("\n4. Inserting products...")
        products = generate_products(5000, category_map=category_map)
        insert_data(conn, "products",
                   ["product_id", "product_code", "product_name", "description", "category_id",
                    "unit_of_measure", "standard_cost", "list_price", "status", "created_at", "product_type", "finished_good_id"], products)
        
        # 5. Employees (depends on departments)
        print("\n5. Inserting employees...")
        cursor.execute("SELECT department_id FROM departments LIMIT 5000")
        department_ids = [row[0] for row in cursor.fetchall()]
        employees = generate_employees(5000, department_ids)
        insert_data(conn, "employees",
                   ["employee_id", "employee_code", "first_name", "last_name", "email",
                    "department_id", "job_title", "status", "created_at"], employees)
        
        # Now fetch IDs for foreign keys
        print("\n📋 Fetching IDs for foreign key relationships...")
        cursor.execute("SELECT category_id FROM categories")
        category_ids = [row[0] for row in cursor.fetchall()]
        
        cursor.execute("SELECT supplier_id FROM suppliers LIMIT 5000")
        supplier_ids = [row[0] for row in cursor.fetchall()]
        
        cursor.execute("SELECT department_id FROM departments LIMIT 5000")
        department_ids = [row[0] for row in cursor.fetchall()]
        
        cursor.execute("SELECT employee_id FROM employees LIMIT 5000")
        employee_ids = [row[0] for row in cursor.fetchall()]
        
        cursor.execute("SELECT product_id FROM products LIMIT 5000")
        product_ids = [row[0] for row in cursor.fetchall()]
        
        print(f"  Categories: {len(category_ids)}, Suppliers: {len(supplier_ids)}, "
              f"Departments: {len(department_ids)}, Employees: {len(employee_ids)}, "
              f"Products: {len(product_ids)}")
        
        # Update products with category_ids
        print("\n6. Updating products with category IDs...")
        cursor.execute("SELECT product_id FROM products LIMIT 5000")
        all_product_ids = [row[0] for row in cursor.fetchall()]
        for product_id in all_product_ids[:len(category_ids)]:
            cursor.execute(
                "UPDATE products SET category_id = %s WHERE product_id = %s",
                (random.choice(category_ids), product_id)
            )
        conn.commit()
        print("✅ Products updated with categories!")
        
        # 7. Purchase Orders (depends on suppliers, departments, employees)
        print("\n7. Inserting purchase orders...")
        pos = generate_purchase_orders(5000, supplier_ids, department_ids, employee_ids)
        insert_data(conn, "purchase_orders",
                   ["po_id", "po_number", "supplier_id", "department_id", "requested_by",
                    "order_date", "expected_delivery_date", "status", "total_amount"], pos)
        
        cursor.execute("SELECT po_id FROM purchase_orders LIMIT 5000")
        po_ids = [row[0] for row in cursor.fetchall()]
        
        # 8. Purchase Order Items (depends on POs and products)
        print("\n8. Inserting purchase order items...")
        po_items = generate_po_items(5000, po_ids, product_ids)
        insert_data(conn, "purchase_order_items", 
                   ["po_item_id", "po_id", "product_id", "quantity", 
                    "unit_price", "line_total"], po_items)
        
        cursor.execute("SELECT po_item_id FROM purchase_order_items LIMIT 5000")
        po_item_ids = [row[0] for row in cursor.fetchall()]
        
        # 9. Invoices (depends on suppliers and POs)
        print("\n9. Inserting invoices...")
        invoices = generate_invoices(5000, supplier_ids, po_ids)
        insert_data(conn, "invoices",
                   ["invoice_id", "invoice_number", "supplier_id", "po_id", "invoice_date", "due_date",
                    "payment_date", "subtotal", "tax_amount", "shipping_cost", "discount_amount", "total_amount",
                    "amount_paid", "currency", "status", "payment_method", "payment_reference", "notes",
                    "created_at", "updated_at"], invoices)
        
        cursor.execute("SELECT invoice_id FROM invoices LIMIT 5000")
        invoice_ids = [row[0] for row in cursor.fetchall()]
        
        # 10. Invoice Items (depends on invoices, PO items, products)
        print("\n10. Inserting invoice items...")
        invoice_items = generate_invoice_items(5000, invoice_ids, po_item_ids, product_ids)
        insert_data(conn, "invoice_items",
                   ["invoice_item_id", "invoice_id", "po_item_id", "product_id", 
                    "line_number", "description", "quantity", "unit_price", 
                    "discount_percent", "tax_percent", "line_total"], invoice_items)
        
        # 11. Contracts (depends on suppliers and employees)
        print("\n11. Inserting contracts...")
        contracts = generate_contracts(5000, supplier_ids, employee_ids)
        insert_data(conn, "contracts",
                   ["contract_id", "contract_number", "supplier_id", "contract_type", "start_date", "end_date",
                    "renewal_date", "total_value", "currency", "status", "payment_terms", "auto_renew",
                    "signed_by", "description", "terms_conditions", "created_at", "updated_at"], contracts)
        
        # 12. Update PO totals
        print("\n12. Updating purchase order totals...")
        cursor.execute("""
            UPDATE purchase_orders po
            SET total_amount = COALESCE((
                SELECT SUM(line_total)
                FROM purchase_order_items
                WHERE po_id = po.po_id
            ), 0)
        """)
        conn.commit()
        print("✅ Purchase orders updated!")
        
        # 13. Generate Sales Data
        print("\n🛒 Generating sales data...")
        
        # 13a. Customers (no dependencies)
        print("\n13a. Inserting customers...")
        customers = generate_customers(5000)
        insert_data(conn, "customers",
                   ["customer_id", "customer_code", "company_name", "contact_name", "email", "phone",
                    "billing_address", "shipping_address", "city", "state", "country",
                    "customer_type", "credit_limit", "payment_terms", "status", "created_at"],
                   customers)
        
        cursor.execute("SELECT customer_id FROM customers LIMIT 5000")
        customer_ids = [row[0] for row in cursor.fetchall()]
        
        # 13b. Update some products to be finished products (needed for sales)
        print("\n13b. Updating products to include finished products...")
        cursor.execute("""
            UPDATE products 
            SET product_type = 'Finished Product'
            WHERE product_id IN (
                SELECT product_id FROM products 
                ORDER BY RANDOM() 
                LIMIT 2500
            )
        """)
        conn.commit()
        print("✅ Updated products to include finished products!")
        
        # Get finished products and sales reps
        cursor.execute("SELECT product_id FROM products WHERE product_type = 'Finished Product' LIMIT 1000")
        finished_product_ids = [row[0] for row in cursor.fetchall()]
        
        cursor.execute("SELECT employee_id FROM employees WHERE job_title ILIKE '%sales%' OR job_title ILIKE '%manager%' LIMIT 1000")
        sales_rep_ids = [row[0] for row in cursor.fetchall()]
        if not sales_rep_ids:
            cursor.execute("SELECT employee_id FROM employees LIMIT 1000")
            sales_rep_ids = [row[0] for row in cursor.fetchall()]
        
        print(f"  Finished Products: {len(finished_product_ids)}")
        print(f"  Sales Reps: {len(sales_rep_ids)}")
        
        # 13c. Sales Orders (depends on customers, employees, finished products)
        print("\n13c. Inserting sales orders...")
        sales_orders = generate_sales_orders(5000, customer_ids, sales_rep_ids, finished_product_ids)
        insert_data(conn, "sales_orders",
                   ["so_id", "so_number", "customer_id", "order_date", "required_date", "shipped_date",
                    "status", "sales_rep_id", "total_amount", "discount_amount", "tax_amount",
                    "shipping_cost", "grand_total", "currency", "created_at"],
                   sales_orders)
        
        cursor.execute("SELECT so_id FROM sales_orders LIMIT 5000")
        so_ids = [row[0] for row in cursor.fetchall()]
        
        # 13d. Sales Order Items (depends on sales orders and finished products)
        print("\n13d. Inserting sales order items...")
        sales_order_items = generate_sales_order_items(5000, so_ids, finished_product_ids)
        insert_data(conn, "sales_order_items",
                   ["so_item_id", "so_id", "product_id", "quantity", "unit_price", "discount_percent",
                    "line_total", "status", "created_at"],
                   sales_order_items)
        
        cursor.execute("SELECT so_item_id FROM sales_order_items LIMIT 5000")
        so_item_ids = [row[0] for row in cursor.fetchall()]
        
        # 13e. Sales Invoices (depends on customers and sales orders)
        print("\n13e. Inserting sales invoices...")
        sales_invoices = generate_sales_invoices(5000, customer_ids, so_ids)
        insert_data(conn, "sales_invoices",
                   ["sales_invoice_id", "invoice_number", "customer_id", "so_id", "invoice_date",
                    "due_date", "total_amount", "amount_paid", "status", "payment_method",
                    "created_at"],
                   sales_invoices)
        
        cursor.execute("SELECT sales_invoice_id FROM sales_invoices LIMIT 5000")
        sales_invoice_ids = [row[0] for row in cursor.fetchall()]
        
        # 13f. Sales Invoice Items (depends on sales invoices, sales order items, products)
        print("\n13f. Inserting sales invoice items...")
        sales_invoice_items = generate_sales_invoice_items(5000, sales_invoice_ids, so_item_ids, finished_product_ids)
        insert_data(conn, "sales_invoice_items",
                   ["sales_invoice_item_id", "sales_invoice_id", "so_item_id", "product_id",
                    "quantity", "unit_price", "line_total"],
                   sales_invoice_items)
        
        print("\n✅ Data generation complete!")
        print("\nSummary:")
        cursor.execute("SELECT 'suppliers' as table_name, COUNT(*) as count FROM suppliers UNION ALL "
                      "SELECT 'categories', COUNT(*) FROM categories UNION ALL "
                      "SELECT 'products', COUNT(*) FROM products UNION ALL "
                      "SELECT 'departments', COUNT(*) FROM departments UNION ALL "
                      "SELECT 'employees', COUNT(*) FROM employees UNION ALL "
                      "SELECT 'purchase_orders', COUNT(*) FROM purchase_orders UNION ALL "
                      "SELECT 'purchase_order_items', COUNT(*) FROM purchase_order_items UNION ALL "
                      "SELECT 'invoices', COUNT(*) FROM invoices UNION ALL "
                      "SELECT 'invoice_items', COUNT(*) FROM invoice_items UNION ALL "
                      "SELECT 'contracts', COUNT(*) FROM contracts UNION ALL "
                      "SELECT 'customers', COUNT(*) FROM customers UNION ALL "
                      "SELECT 'sales_orders', COUNT(*) FROM sales_orders UNION ALL "
                      "SELECT 'sales_order_items', COUNT(*) FROM sales_order_items UNION ALL "
                      "SELECT 'sales_invoices', COUNT(*) FROM sales_invoices UNION ALL "
                      "SELECT 'sales_invoice_items', COUNT(*) FROM sales_invoice_items")
        
        for row in cursor.fetchall():
            print(f"  {row[0]}: {row[1]:,} rows")
        
        conn.close()
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

