#!/usr/bin/env python3
"""
Generate CSV files with new category structure and realistic data.
This script generates CSV files directly without requiring database connection.
"""
import csv
import random
import uuid
from datetime import datetime, timedelta
from pathlib import Path

# Import new structures
try:
    from category_structure import generate_category_hierarchy
    from product_names import get_random_product_for_category, get_all_categories_with_products
    from supplier_names import get_supplier_name, ALL_SUPPLIER_NAMES
    USE_NEW_STRUCTURE = True
except ImportError:
    USE_NEW_STRUCTURE = False
    print("⚠️  Warning: New structure modules not found. Using fallback data.")

# Output directory
OUTPUT_DIR = Path(__file__).parent / "exports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Sample data
CITIES = ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia",
          "San Antonio", "San Diego", "Dallas", "San Jose", "Austin", "Jacksonville",
          "Fort Worth", "Columbus", "Charlotte", "San Francisco", "Indianapolis",
          "Seattle", "Denver", "Boston", "Washington", "El Paso", "Nashville",
          "Detroit", "Oklahoma City", "Portland", "Las Vegas", "Memphis", "Louisville"]

STATES = ["NY", "CA", "IL", "TX", "AZ", "PA", "FL", "OH", "NC", "GA", "MI", "WA",
          "CO", "MA", "TN", "IN", "OR", "NV", "KY", "AL", "SC", "LA", "OK", "UT"]

DEPARTMENT_NAMES = [
    "IT Department", "Human Resources", "Finance", "Operations", "Sales",
    "Marketing", "Procurement", "Legal", "Engineering", "Quality Assurance",
    "Customer Service", "Research & Development", "Manufacturing", "Logistics",
    "Facilities Management", "Security", "Compliance", "Training", "Administration"
]

FIRST_NAMES = [
    "James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda",
    "William", "Elizabeth", "David", "Barbara", "Richard", "Susan", "Joseph",
    "Jessica", "Thomas", "Sarah", "Charles", "Karen", "Christopher", "Nancy"
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Wilson", "Anderson", "Thomas",
    "Taylor", "Moore", "Jackson", "Martin", "Lee", "Thompson", "White", "Harris"
]

def generate_categories_csv():
    """Generate categories.csv with new hierarchical structure."""
    print("Generating categories.csv...")
    
    if USE_NEW_STRUCTURE:
        categories = generate_category_hierarchy()
    else:
        # Fallback
        categories = []
        for i in range(100):
            categories.append((
                str(uuid.uuid4()),
                f"CAT{i+1:06d}",
                f"Category {i+1}",
                None,
                f"Description for Category {i+1}",
                datetime.now().isoformat()
            ))
    
    output_file = OUTPUT_DIR / "categories.csv"
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['category_id', 'category_code', 'category_name', 'parent_category_id', 'description', 'created_at'])
        
        for cat in categories:
            if len(cat) == 5:
                # Add created_at if missing
                cat = cat + (datetime.now().isoformat(),)
            writer.writerow(cat)
    
    print(f"  ✅ Generated {len(categories)} categories")
    return [cat[0] for cat in categories]  # Return category IDs

def generate_suppliers_csv(count=10000):
    """Generate suppliers.csv with realistic names."""
    print("Generating suppliers.csv...")
    
    suppliers = []
    for i in range(count):
        supplier_id = str(uuid.uuid4())
        supplier_code = f"SUP{i+1:06d}"
        
        if USE_NEW_STRUCTURE:
            company_name = get_supplier_name(i)
        else:
            company_name = f"Company {i+1} Inc"
        
        # Add suffix if not present
        if not any(suffix in company_name for suffix in ['Inc', 'LLC', 'Ltd', 'Corp', 'Co', 'Group']):
            if random.random() > 0.3:
                company_name += f" {random.choice(['Inc', 'LLC', 'Ltd', 'Corp', 'Co'])}"
        
        contact_name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
        email = f"contact{i+1}@{company_name.lower().replace(' ', '').replace(',', '')}.com"
        phone = f"+1-{random.randint(200,999)}-{random.randint(100,999)}-{random.randint(1000,9999)}"
        city = random.choice(CITIES)
        state = random.choice(STATES)
        country = "USA"
        supplier_type = random.choice(["Manufacturer", "Distributor", "Service Provider", "Retailer"])
        status = random.choice(["Active", "Active", "Active", "Inactive"])
        credit_limit = round(random.uniform(10000, 1000000), 2)
        payment_terms = random.choice(["Net 30", "Net 60", "Due on Receipt", "Net 15"])
        rating = round(random.uniform(3.0, 5.0), 2)
        created_at = (datetime.now() - timedelta(days=random.randint(0, 3650))).isoformat()
        
        suppliers.append([
            supplier_id, supplier_code, company_name, contact_name, email, phone,
            city, state, country, supplier_type, status, credit_limit,
            payment_terms, rating, created_at
        ])
    
    output_file = OUTPUT_DIR / "suppliers.csv"
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'supplier_id', 'supplier_code', 'company_name', 'contact_name', 'email', 'phone',
            'city', 'state', 'country', 'supplier_type', 'status', 'credit_limit',
            'payment_terms', 'rating', 'created_at'
        ])
        writer.writerows(suppliers)
    
    print(f"  ✅ Generated {len(suppliers)} suppliers")
    return [s[0] for s in suppliers]  # Return supplier IDs

def generate_products_csv(category_ids, count=10000):
    """Generate products.csv with realistic names matching categories."""
    print("Generating products.csv...")
    
    products = []
    
    if USE_NEW_STRUCTURE:
        all_category_products = get_all_categories_with_products()
    else:
        all_category_products = []
    
    for i in range(count):
        product_id = str(uuid.uuid4())
        product_code = f"PRD{i+1:06d}"
        
        if USE_NEW_STRUCTURE and all_category_products:
            # Use realistic product names
            parent_category, subcategory = random.choice(all_category_products)
            product_name = get_random_product_for_category(parent_category, subcategory)
            
            # Add variation
            if random.random() > 0.7:
                variations = ["Pro", "Elite", "Standard", "Premium", "Basic"]
                product_name = f"{product_name} - {random.choice(variations)}"
        else:
            # Fallback
            product_names = ["Laptop", "Chair", "Desk", "Monitor", "Keyboard", "Mouse", "Printer", "Paper"]
            product_name = f"{random.choice(product_names)} {random.choice(['Pro', 'Elite', 'Standard'])} {i%100}"
        
        description = f"High-quality {product_name.lower()} for professional use."
        category_id = random.choice(category_ids) if category_ids else None
        
        # Determine unit and pricing
        unit_of_measure = "EA"
        price_range = (10, 1000)
        
        if "software" in product_name.lower() or "license" in product_name.lower():
            unit_of_measure = "LIC"
            price_range = (100, 10000)
        elif "furniture" in product_name.lower() or "chair" in product_name.lower() or "desk" in product_name.lower():
            price_range = (200, 5000)
        elif "equipment" in product_name.lower() or "machine" in product_name.lower():
            price_range = (500, 50000)
        
        standard_cost = round(random.uniform(*price_range), 2)
        list_price = round(standard_cost * random.uniform(1.1, 1.5), 2)
        status = random.choice(["Active", "Active", "Active", "Discontinued"])
        created_at = (datetime.now() - timedelta(days=random.randint(0, 1825))).isoformat()
        
        products.append([
            product_id, product_code, product_name, description, category_id,
            unit_of_measure, standard_cost, list_price, status, created_at,
            "Finished Product", None  # product_type, finished_good_id
        ])
    
    output_file = OUTPUT_DIR / "products.csv"
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'product_id', 'product_code', 'product_name', 'description', 'category_id',
            'unit_of_measure', 'standard_cost', 'list_price', 'status', 'created_at',
            'product_type', 'finished_good_id'
        ])
        writer.writerows(products)
    
    print(f"  ✅ Generated {len(products)} products")
    return [p[0] for p in products]  # Return product IDs

def generate_departments_csv(count=10000):
    """Generate departments.csv."""
    print("Generating departments.csv...")
    
    departments = []
    for i in range(count):
        dept_id = str(uuid.uuid4())
        dept_code = f"DEPT{i+1:04d}"
        
        if i < len(DEPARTMENT_NAMES):
            dept_name = DEPARTMENT_NAMES[i]
        else:
            dept_name = f"Department {i+1}"
        
        cost_center = f"CC{random.randint(1000,9999)}"
        manager_name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
        budget_allocated = round(random.uniform(50000, 5000000), 2)
        fiscal_year = random.randint(2020, 2024)
        location = random.choice(CITIES)
        
        departments.append([
            dept_id, dept_code, dept_name, cost_center, manager_name,
            budget_allocated, fiscal_year, location
        ])
    
    output_file = OUTPUT_DIR / "departments.csv"
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'department_id', 'department_code', 'department_name', 'cost_center',
            'manager_name', 'budget_allocated', 'fiscal_year', 'location'
        ])
        writer.writerows(departments)
    
    print(f"  ✅ Generated {len(departments)} departments")
    return [d[0] for d in departments]  # Return department IDs

def generate_employees_csv(department_ids, count=10000):
    """Generate employees.csv."""
    print("Generating employees.csv...")
    
    employees = []
    for i in range(count):
        emp_id = str(uuid.uuid4())
        emp_code = f"EMP{i+1:06d}"
        first_name = random.choice(FIRST_NAMES)
        last_name = random.choice(LAST_NAMES)
        email = f"{first_name.lower()}.{last_name.lower()}{i}@company.com"
        phone = f"+1-{random.randint(200,999)}-{random.randint(100,999)}-{random.randint(1000,9999)}"
        department_id = random.choice(department_ids) if department_ids else None
        job_title = random.choice(["Manager", "Analyst", "Specialist", "Coordinator", "Engineer", "Developer"])
        status = random.choice(["Active", "Active", "Active", "Inactive"])
        hire_date = (datetime.now() - timedelta(days=random.randint(0, 3650))).date().isoformat()
        created_at = datetime.now().isoformat()
        
        employees.append([
            emp_id, emp_code, first_name, last_name, email, phone,
            department_id, job_title, None, hire_date, status, created_at
        ])
    
    output_file = OUTPUT_DIR / "employees.csv"
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'employee_id', 'employee_code', 'first_name', 'last_name', 'email', 'phone',
            'department_id', 'job_title', 'manager_id', 'hire_date', 'status', 'created_at'
        ])
        writer.writerows(employees)
    
    print(f"  ✅ Generated {len(employees)} employees")
    return [e[0] for e in employees]  # Return employee IDs

def generate_purchase_orders_csv(supplier_ids, department_ids, employee_ids, count=10000):
    """Generate purchase_orders.csv."""
    print("Generating purchase_orders.csv...")
    
    pos = []
    for i in range(count):
        po_id = str(uuid.uuid4())
        order_date = datetime.now() - timedelta(days=random.randint(0, 1825))
        order_year = order_date.year
        po_number = f"PO-{order_year}-{i+1:06d}"
        
        supplier_id = random.choice(supplier_ids) if supplier_ids else None
        department_id = random.choice(department_ids) if department_ids else None
        requested_by = random.choice(employee_ids) if employee_ids else None
        approved_by = random.choice(employee_ids) if employee_ids else None
        
        expected_delivery = order_date + timedelta(days=random.randint(7, 60))
        actual_delivery = expected_delivery + timedelta(days=random.randint(-5, 10)) if random.random() > 0.3 else None
        
        status = random.choice(["Approved", "Sent", "Partially Received", "Received", "Received", "Closed"])
        priority = random.choice(["Low", "Medium", "High", "Urgent"])
        
        subtotal = round(random.uniform(100, 50000), 2)
        tax = round(subtotal * random.uniform(0.05, 0.15), 2)
        shipping = round(random.uniform(0, 500), 2)
        total = subtotal + tax + shipping
        
        pos.append([
            po_id, po_number, supplier_id, department_id, requested_by,
            order_date.date().isoformat(), expected_delivery.date().isoformat(),
            status, total, order_date.isoformat()
        ])
    
    output_file = OUTPUT_DIR / "purchase_orders.csv"
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'po_id', 'po_number', 'supplier_id', 'department_id', 'requested_by',
            'order_date', 'expected_delivery_date', 'status', 'total_amount', 'created_at'
        ])
        writer.writerows(pos)
    
    print(f"  ✅ Generated {len(pos)} purchase orders")
    return [p[0] for p in pos]  # Return PO IDs

def generate_purchase_order_items_csv(po_ids, product_ids, count=10000):
    """Generate purchase_order_items.csv."""
    print("Generating purchase_order_items.csv...")
    
    items = []
    for i in range(count):
        item_id = str(uuid.uuid4())
        po_id = random.choice(po_ids) if po_ids else None
        product_id = random.choice(product_ids) if product_ids else None
        quantity = random.randint(1, 100)
        unit_price = round(random.uniform(10, 1000), 2)
        line_total = round(quantity * unit_price, 2)
        
        items.append([
            item_id, po_id, product_id, quantity, unit_price, line_total, None  # finished_good_id
        ])
    
    output_file = OUTPUT_DIR / "purchase_order_items.csv"
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'po_item_id', 'po_id', 'product_id', 'quantity', 'unit_price', 'line_total', 'finished_good_id'
        ])
        writer.writerows(items)
    
    print(f"  ✅ Generated {len(items)} purchase order items")

def generate_invoices_csv(supplier_ids, po_ids, count=10000):
    """Generate invoices.csv."""
    print("Generating invoices.csv...")
    
    invoices = []
    for i in range(count):
        inv_id = str(uuid.uuid4())
        inv_date = datetime.now() - timedelta(days=random.randint(0, 1825))
        inv_year = inv_date.year
        invoice_number = f"INV-{inv_year}-{i+1:06d}"
        
        supplier_id = random.choice(supplier_ids) if supplier_ids else None
        po_id = random.choice(po_ids) if po_ids and random.random() > 0.2 else None
        
        due_date = inv_date + timedelta(days=random.randint(15, 60))
        payment_date = inv_date + timedelta(days=random.randint(1, 45)) if random.random() > 0.3 else None
        
        subtotal = round(random.uniform(100, 50000), 2)
        tax = round(subtotal * random.uniform(0.05, 0.15), 2)
        shipping = round(random.uniform(0, 500), 2)
        discount = round(random.uniform(0, subtotal * 0.1), 2)
        total = subtotal + tax + shipping - discount
        
        status = random.choice(["Paid", "Paid", "Paid", "Partially Paid", "Pending", "Pending", "Overdue"])
        amount_paid = total if status == "Paid" else (round(total * random.uniform(0.3, 0.9), 2) if status == "Partially Paid" else 0)
        
        invoices.append([
            inv_id, invoice_number, supplier_id, po_id,
            inv_date.date().isoformat(), due_date.date().isoformat(),
            total, status, inv_date.isoformat()
        ])
    
    output_file = OUTPUT_DIR / "invoices.csv"
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'invoice_id', 'invoice_number', 'supplier_id', 'po_id',
            'invoice_date', 'due_date', 'total_amount', 'status', 'created_at'
        ])
        writer.writerows(invoices)
    
    print(f"  ✅ Generated {len(invoices)} invoices")
    return [inv[0] for inv in invoices]  # Return invoice IDs

def generate_invoice_items_csv(invoice_ids, product_ids, count=10000):
    """Generate invoice_items.csv."""
    print("Generating invoice_items.csv...")
    
    items = []
    for i in range(count):
        item_id = str(uuid.uuid4())
        invoice_id = random.choice(invoice_ids) if invoice_ids else None
        product_id = random.choice(product_ids) if product_ids else None
        quantity = random.randint(1, 50)
        unit_price = round(random.uniform(10, 1000), 2)
        line_total = round(quantity * unit_price, 2)
        
        items.append([
            item_id, invoice_id, product_id, quantity, unit_price, line_total, None  # finished_good_id
        ])
    
    output_file = OUTPUT_DIR / "invoice_items.csv"
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'invoice_item_id', 'invoice_id', 'product_id', 'quantity', 'unit_price', 'line_total', 'finished_good_id'
        ])
        writer.writerows(items)
    
    print(f"  ✅ Generated {len(items)} invoice items")

def generate_contracts_csv(supplier_ids, employee_ids, count=10000):
    """Generate contracts.csv."""
    print("Generating contracts.csv...")
    
    contracts = []
    for i in range(count):
        contract_id = str(uuid.uuid4())
        start_date = datetime.now() - timedelta(days=random.randint(0, 1825))
        contract_year = start_date.year
        contract_number = f"CNT-{contract_year}-{i+1:06d}"
        
        supplier_id = random.choice(supplier_ids) if supplier_ids else None
        end_date = start_date + timedelta(days=random.randint(180, 1095))
        renewal_date = end_date + timedelta(days=30) if random.random() > 0.5 else None
        
        total_value = round(random.uniform(10000, 1000000), 2)
        status = random.choice(["Active", "Active", "Active", "Expired", "Terminated"])
        
        contracts.append([
            contract_id, contract_number, supplier_id,
            start_date.date().isoformat(), end_date.date().isoformat(),
            renewal_date.date().isoformat() if renewal_date else None,
            total_value, "USD", status, random.choice(["Net 30", "Net 60", "Due on Receipt"]),
            random.choice([True, False]), random.choice(employee_ids) if employee_ids else None,
            f"Contract description for {contract_number}",
            f"Terms and conditions for contract {contract_number}",
            start_date.isoformat(), datetime.now().isoformat()
        ])
    
    output_file = OUTPUT_DIR / "contracts.csv"
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'contract_id', 'contract_number', 'supplier_id',
            'start_date', 'end_date', 'renewal_date',
            'total_value', 'currency', 'status', 'payment_terms',
            'auto_renew', 'signed_by', 'description', 'terms',
            'created_at', 'updated_at'
        ])
        writer.writerows(contracts)
    
    print(f"  ✅ Generated {len(contracts)} contracts")

def main():
    """Generate all CSV files."""
    print("=" * 60)
    print("📊 GENERATING CSV FILES WITH NEW STRUCTURE")
    print("=" * 60)
    print()
    
    # Generate in dependency order
    category_ids = generate_categories_csv()
    supplier_ids = generate_suppliers_csv(10000)
    department_ids = generate_departments_csv(10000)
    product_ids = generate_products_csv(category_ids, 10000)
    employee_ids = generate_employees_csv(department_ids, 10000)
    po_ids = generate_purchase_orders_csv(supplier_ids, department_ids, employee_ids, 10000)
    generate_purchase_order_items_csv(po_ids, product_ids, 10000)
    invoice_ids = generate_invoices_csv(supplier_ids, po_ids, 10000)
    generate_invoice_items_csv(invoice_ids, product_ids, 10000)
    generate_contracts_csv(supplier_ids, employee_ids, 10000)
    
    print()
    print("=" * 60)
    print("✅ ALL CSV FILES GENERATED SUCCESSFULLY!")
    print("=" * 60)
    print(f"\n📁 Files saved to: {OUTPUT_DIR.absolute()}")
    print("\n📊 Generated files:")
    for csv_file in sorted(OUTPUT_DIR.glob("*.csv")):
        file_size = csv_file.stat().st_size / 1024  # KB
        print(f"   • {csv_file.name} ({file_size:.1f} KB)")

if __name__ == "__main__":
    main()

