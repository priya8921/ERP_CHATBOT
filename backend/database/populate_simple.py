#!/usr/bin/env python3
"""
Simple script to populate procurement database with ~10k rows per table
Uses direct SQL generation for efficiency
"""
import subprocess
import random
from datetime import datetime, timedelta

# Import new category structure
try:
    from category_structure import generate_category_hierarchy
    USE_NEW_CATEGORIES = True
except ImportError:
    USE_NEW_CATEGORIES = False

def generate_sql_inserts():
    """Generate SQL INSERT statements"""
    
    sql_statements = []
    
    # TRUNCATE all tables first (in reverse dependency order to avoid FK violations)
    print("Adding TRUNCATE statements...")
    sql_statements.append("""
-- Clear all existing data (in reverse dependency order)
TRUNCATE TABLE invoice_items CASCADE;
TRUNCATE TABLE invoices CASCADE;
TRUNCATE TABLE purchase_order_items CASCADE;
TRUNCATE TABLE purchase_orders CASCADE;
TRUNCATE TABLE contracts CASCADE;
TRUNCATE TABLE employees CASCADE;
TRUNCATE TABLE products CASCADE;
TRUNCATE TABLE categories CASCADE;
TRUNCATE TABLE departments CASCADE;
TRUNCATE TABLE suppliers CASCADE;
""")
    
    # 1. Suppliers (10k)
    print("Generating suppliers...")
    for i in range(10000):
        sql_statements.append(f"""
INSERT INTO suppliers (supplier_code, company_name, contact_name, email, phone, city, state, country, 
    supplier_type, status, credit_limit, payment_terms, rating)
VALUES ('SUP{i+1:06d}', 'Company {i+1} Inc', 'Contact {i+1}', 'contact{i+1}@company{i+1}.com', 
    '+1-555-{random.randint(100,999):03d}-{random.randint(1000,9999):04d}', 
    'City {i%50}', 'ST{i%20}', 'USA', 
    '{random.choice(["Manufacturer", "Distributor", "Service Provider"])}', 
    '{random.choice(["Active", "Active", "Active", "Inactive"])}',
    {random.randint(10000, 1000000)}, 
    '{random.choice(["Net 30", "Net 60", "Due on Receipt"])}',
    {round(random.uniform(3.0, 5.0), 2)});
""")
    
    # 2. Categories (using new hierarchical structure)
    print("Generating categories...")
    if USE_NEW_CATEGORIES:
        # Use new category structure
        category_hierarchy = generate_category_hierarchy()
        for category_id, category_code, category_name, parent_category_id, description in category_hierarchy:
            parent_sql = f"'{parent_category_id}'" if parent_category_id else "NULL"
            # Escape single quotes in names
            category_name_escaped = category_name.replace("'", "''")
            description_escaped = description.replace("'", "''")
            sql_statements.append(f"""
INSERT INTO categories (category_id, category_code, category_name, parent_category_id, description)
VALUES ('{category_id}', '{category_code}', '{category_name_escaped}', {parent_sql}, '{description_escaped}');
""")
    else:
        # Fallback to old method
        categories = ["Office Supplies", "IT Equipment", "Furniture", "Electronics", "Raw Materials",
                      "Packaging", "Tools", "Safety", "Cleaning", "Medical", "Food", "Automotive",
                      "Construction", "Textiles", "Chemicals", "Energy", "Software", "Services"]
        for i in range(10000):
            if i < len(categories):
                cat_name = categories[i]
            else:
                cat_name = f"Category {i+1}"
            sql_statements.append(f"""
INSERT INTO categories (category_code, category_name, description)
VALUES ('CAT{i+1:06d}', '{cat_name}', 'Description for {cat_name}');
""")
    
    # 3. Products (10k) - will update category_id later
    print("Generating products...")
    products = ["Laptop", "Chair", "Desk", "Monitor", "Keyboard", "Mouse", "Printer", "Paper",
                "Pen", "Folder", "Binder", "Stapler", "Calculator", "Phone", "Tablet"]
    for i in range(10000):
        prod_name = random.choice(products) + f" {random.choice(['Pro', 'Elite', 'Standard'])} {i%100}"
        sql_statements.append(f"""
INSERT INTO products (product_code, product_name, description, unit_of_measure, 
    standard_cost, list_price, status)
VALUES ('PRD{i+1:06d}', '{prod_name}', 'Description for {prod_name}', 
    '{random.choice(["EA", "KG", "L", "BOX"])}',
    {round(random.uniform(10, 1000), 2)},
    {round(random.uniform(15, 1500), 2)},
    '{random.choice(["Active", "Active", "Active", "Discontinued"])}');
""")
    
    # 4. Departments (10k)
    print("Generating departments...")
    depts = ["IT", "HR", "Finance", "Operations", "Sales", "Marketing", "Procurement", "Legal",
             "Engineering", "QA", "Customer Service", "R&D", "Manufacturing", "Logistics"]
    for i in range(10000):
        if i < len(depts):
            dept_name = f"{depts[i]} Department"
        else:
            dept_name = f"Department {i+1}"
        sql_statements.append(f"""
INSERT INTO departments (department_code, department_name, cost_center, manager_name, budget_allocated)
VALUES ('DEPT{i+1:04d}', '{dept_name}', 'CC{random.randint(1000,9999)}', 
    'Manager {i+1}', {round(random.uniform(50000, 5000000), 2)});
""")
    
    # 5. Employees (10k)
    print("Generating employees...")
    first_names = ["James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis"]
    for i in range(10000):
        first = random.choice(first_names)
        last = random.choice(last_names)
        sql_statements.append(f"""
INSERT INTO employees (employee_code, first_name, last_name, email, department_id, job_title, status)
VALUES ('EMP{i+1:06d}', '{first}', '{last}', '{first.lower()}.{last.lower()}{i}@company.com',
    (SELECT department_id FROM departments ORDER BY RANDOM() LIMIT 1),
    '{random.choice(["Manager", "Analyst", "Specialist", "Coordinator", "Engineer"])}',
    '{random.choice(["Active", "Active", "Active", "Inactive"])}');
""")
    
    # Update products with category_ids
    print("Updating products with categories...")
    sql_statements.append("""
UPDATE products SET category_id = (SELECT category_id FROM categories ORDER BY RANDOM() LIMIT 1)
WHERE category_id IS NULL;
""")
    
    # 6. Purchase Orders (10k) - 5 years of data
    print("Generating purchase orders...")
    for i in range(10000):
        order_date = datetime.now() - timedelta(days=random.randint(0, 1825))  # 5 years
        expected_delivery = order_date + timedelta(days=random.randint(7, 60))
        total = round(random.uniform(100, 50000), 2)
        order_year = order_date.year  # Use actual order date year
        sql_statements.append(f"""
INSERT INTO purchase_orders (po_number, supplier_id, department_id, requested_by, 
    order_date, expected_delivery_date, status, total_amount)
VALUES ('PO-{order_year}-{i+1:06d}',
    (SELECT supplier_id FROM suppliers ORDER BY RANDOM() LIMIT 1),
    (SELECT department_id FROM departments ORDER BY RANDOM() LIMIT 1),
    (SELECT employee_id FROM employees ORDER BY RANDOM() LIMIT 1),
    '{order_date.date()}', '{expected_delivery.date()}',
    '{random.choice(["Approved", "Sent", "Received", "Received", "Closed"])}',
    {total});
""")
    
    # 7. Purchase Order Items (10k)
    print("Generating purchase order items...")
    for i in range(10000):
        qty = random.randint(1, 100)
        price = round(random.uniform(10, 1000), 2)
        total = qty * price
        sql_statements.append(f"""
INSERT INTO purchase_order_items (po_id, product_id, quantity, unit_price, line_total)
VALUES (
    (SELECT po_id FROM purchase_orders ORDER BY RANDOM() LIMIT 1),
    (SELECT product_id FROM products ORDER BY RANDOM() LIMIT 1),
    {qty}, {price}, {total}
);
""")
    
    # 8. Invoices (10k) - 5 years of data
    print("Generating invoices...")
    for i in range(10000):
        inv_date = datetime.now() - timedelta(days=random.randint(0, 1825))  # 5 years
        due_date = inv_date + timedelta(days=random.randint(15, 60))
        total = round(random.uniform(100, 50000), 2)
        inv_year = inv_date.year  # Use actual invoice date year
        sql_statements.append(f"""
INSERT INTO invoices (invoice_number, supplier_id, po_id, invoice_date, due_date, total_amount, status)
VALUES ('INV-{inv_year}-{i+1:06d}',
    (SELECT supplier_id FROM suppliers ORDER BY RANDOM() LIMIT 1),
    (SELECT po_id FROM purchase_orders ORDER BY RANDOM() LIMIT 1),
    '{inv_date.date()}', '{due_date.date()}', {total},
    '{random.choice(["Paid", "Paid", "Paid", "Pending", "Pending", "Overdue"])}');
""")
    
    # 9. Invoice Items (10k)
    print("Generating invoice items...")
    for i in range(10000):
        qty = random.randint(1, 50)
        price = round(random.uniform(10, 1000), 2)
        total = qty * price
        sql_statements.append(f"""
INSERT INTO invoice_items (invoice_id, product_id, quantity, unit_price, line_total)
VALUES (
    (SELECT invoice_id FROM invoices ORDER BY RANDOM() LIMIT 1),
    (SELECT product_id FROM products ORDER BY RANDOM() LIMIT 1),
    {qty}, {price}, {total}
);
""")
    
    # 10. Contracts (10k) - 5 years of data
    print("Generating contracts...")
    for i in range(10000):
        start_date = datetime.now() - timedelta(days=random.randint(0, 1825))  # 5 years
        end_date = start_date + timedelta(days=random.randint(180, 1095))
        value = round(random.uniform(10000, 1000000), 2)
        contract_year = start_date.year  # Use actual start date year
        sql_statements.append(f"""
INSERT INTO contracts (contract_number, supplier_id, start_date, end_date, total_value, status)
VALUES ('CNT-{contract_year}-{i+1:06d}',
    (SELECT supplier_id FROM suppliers ORDER BY RANDOM() LIMIT 1),
    '{start_date.date()}', '{end_date.date()}', {value},
    '{random.choice(["Active", "Active", "Active", "Expired", "Terminated"])}');
""")
    
    return sql_statements

def main():
    print("Generating SQL statements...")
    sql_statements = generate_sql_inserts()
    
    print(f"\nGenerated {len(sql_statements)} SQL statements")
    print("Writing to file...")
    
    with open('populate_data.sql', 'w') as f:
        f.write("BEGIN;\n")
        for sql in sql_statements:
            f.write(sql)
        f.write("COMMIT;\n")
    
    print("✅ SQL file created: populate_data.sql")
    print(f"Total statements: {len(sql_statements)}")
    print("\nTo populate database, run:")
    print("  cat populate_data.sql | docker-compose exec -T postgres psql -U procurement_user -d procurement_db")

if __name__ == "__main__":
    main()

