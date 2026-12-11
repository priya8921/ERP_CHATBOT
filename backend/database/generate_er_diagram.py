#!/usr/bin/env python3
"""
Generate ER Diagram for Procurement Database
Creates a visual representation using graphviz or mermaid syntax
"""
import subprocess
import sys

def generate_mermaid_diagram():
    """Generate Mermaid ER diagram syntax"""
    
    mermaid = """
erDiagram
    SUPPLIERS ||--o{ PURCHASE_ORDERS : "supplies"
    SUPPLIERS ||--o{ INVOICES : "bills"
    SUPPLIERS ||--o{ CONTRACTS : "has"
    
    CATEGORIES ||--o{ PRODUCTS : "contains"
    PRODUCTS ||--o{ PURCHASE_ORDER_ITEMS : "ordered_in"
    PRODUCTS ||--o{ INVOICE_ITEMS : "invoiced_in"
    
    DEPARTMENTS ||--o{ EMPLOYEES : "employs"
    DEPARTMENTS ||--o{ PURCHASE_ORDERS : "requests"
    
    EMPLOYEES ||--o{ PURCHASE_ORDERS : "requests"
    EMPLOYEES ||--o{ PURCHASE_ORDERS : "approves"
    
    PURCHASE_ORDERS ||--o{ PURCHASE_ORDER_ITEMS : "contains"
    PURCHASE_ORDERS ||--o{ INVOICES : "generates"
    
    INVOICES ||--o{ INVOICE_ITEMS : "contains"
    PURCHASE_ORDER_ITEMS ||--o{ INVOICE_ITEMS : "matches"
    
    SUPPLIERS {
        uuid supplier_id PK
        string supplier_code UK
        string company_name
        string contact_name
        string email
        string phone
        string city
        string state
        string country
        string supplier_type
        string status
        decimal credit_limit
        string payment_terms
        decimal rating
        timestamp created_at
    }
    
    CATEGORIES {
        uuid category_id PK
        string category_code UK
        string category_name
        uuid parent_category_id FK
        text description
        timestamp created_at
    }
    
    PRODUCTS {
        uuid product_id PK
        string product_code UK
        string product_name
        text description
        uuid category_id FK
        string unit_of_measure
        decimal standard_cost
        decimal list_price
        string status
        timestamp created_at
    }
    
    DEPARTMENTS {
        uuid department_id PK
        string department_code UK
        string department_name
        string cost_center
        string manager_name
        decimal budget_allocated
        timestamp created_at
    }
    
    EMPLOYEES {
        uuid employee_id PK
        string employee_code UK
        string first_name
        string last_name
        string email UK
        uuid department_id FK
        string job_title
        string status
        timestamp created_at
    }
    
    PURCHASE_ORDERS {
        uuid po_id PK
        string po_number UK
        uuid supplier_id FK
        uuid department_id FK
        uuid requested_by FK
        date order_date
        date expected_delivery_date
        string status
        decimal total_amount
        timestamp created_at
    }
    
    PURCHASE_ORDER_ITEMS {
        uuid po_item_id PK
        uuid po_id FK
        uuid product_id FK
        integer quantity
        decimal unit_price
        decimal line_total
        timestamp created_at
    }
    
    INVOICES {
        uuid invoice_id PK
        string invoice_number UK
        uuid supplier_id FK
        uuid po_id FK
        date invoice_date
        date due_date
        decimal total_amount
        string status
        timestamp created_at
    }
    
    INVOICE_ITEMS {
        uuid invoice_item_id PK
        uuid invoice_id FK
        uuid product_id FK
        integer quantity
        decimal unit_price
        decimal line_total
        timestamp created_at
    }
    
    CONTRACTS {
        uuid contract_id PK
        string contract_number UK
        uuid supplier_id FK
        date start_date
        date end_date
        decimal total_value
        string status
        timestamp created_at
    }
"""
    
    return mermaid

def generate_graphviz_diagram():
    """Generate Graphviz DOT format diagram"""
    
    dot = """
digraph ProcurementDatabase {
    rankdir=LR;
    node [shape=box, style=rounded];
    
    // Tables
    suppliers [label="SUPPLIERS\n(supplier_id, company_name,\ncontact_name, email, ...)"];
    categories [label="CATEGORIES\n(category_id, category_name,\nparent_category_id, ...)"];
    products [label="PRODUCTS\n(product_id, product_name,\ncategory_id, price, ...)"];
    departments [label="DEPARTMENTS\n(department_id, department_name,\nbudget_allocated, ...)"];
    employees [label="EMPLOYEES\n(employee_id, first_name,\ndepartment_id, ...)"];
    purchase_orders [label="PURCHASE_ORDERS\n(po_id, po_number,\nsupplier_id, department_id, ...)"];
    purchase_order_items [label="PURCHASE_ORDER_ITEMS\n(po_item_id, po_id,\nproduct_id, quantity, ...)"];
    invoices [label="INVOICES\n(invoice_id, invoice_number,\nsupplier_id, po_id, ...)"];
    invoice_items [label="INVOICE_ITEMS\n(invoice_item_id, invoice_id,\nproduct_id, quantity, ...)"];
    contracts [label="CONTRACTS\n(contract_id, contract_number,\nsupplier_id, dates, ...)"];
    
    // Relationships
    suppliers -> purchase_orders [label="1:N"];
    suppliers -> invoices [label="1:N"];
    suppliers -> contracts [label="1:N"];
    
    categories -> products [label="1:N"];
    products -> purchase_order_items [label="1:N"];
    products -> invoice_items [label="1:N"];
    
    departments -> employees [label="1:N"];
    departments -> purchase_orders [label="1:N"];
    
    employees -> purchase_orders [label="1:N (requested_by)"];
    employees -> purchase_orders [label="1:N (approved_by)"];
    
    purchase_orders -> purchase_order_items [label="1:N"];
    purchase_orders -> invoices [label="1:N"];
    
    invoices -> invoice_items [label="1:N"];
    purchase_order_items -> invoice_items [label="1:N"];
}
"""
    
    return dot

def main():
    print("=" * 60)
    print("Procurement Database ER Diagram Generator")
    print("=" * 60)
    
    # Generate Mermaid diagram
    mermaid = generate_mermaid_diagram()
    with open('backend/database/er_diagram.mmd', 'w') as f:
        f.write(mermaid)
    print("\n✅ Mermaid ER diagram saved to: backend/database/er_diagram.mmd")
    print("   View at: https://mermaid.live/ (paste the content)")
    
    # Generate Graphviz diagram
    dot = generate_graphviz_diagram()
    with open('backend/database/er_diagram.dot', 'w') as f:
        f.write(dot)
    print("✅ Graphviz ER diagram saved to: backend/database/er_diagram.dot")
    
    # Try to generate PNG if graphviz is installed
    try:
        subprocess.run(['dot', '-Tpng', 'backend/database/er_diagram.dot', 
                       '-o', 'backend/database/er_diagram.png'], 
                      check=True, capture_output=True)
        print("✅ PNG diagram generated: backend/database/er_diagram.png")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("   (Install graphviz to generate PNG: brew install graphviz)")
    
    print("\n" + "=" * 60)
    print("View Options:")
    print("=" * 60)
    print("1. Mermaid Live Editor: https://mermaid.live/")
    print("   - Open the site and paste content from er_diagram.mmd")
    print("\n2. VS Code Extension: Install 'Markdown Preview Mermaid Support'")
    print("   - Open er_diagram.mmd in VS Code")
    print("\n3. Online Graphviz: https://dreampuf.github.io/GraphvizOnline/")
    print("   - Paste content from er_diagram.dot")
    print("\n4. Database Tools:")
    print("   - DBeaver (free): https://dbeaver.io/")
    print("   - pgAdmin: https://www.pgadmin.org/")
    print("   - DataGrip (JetBrains): https://www.jetbrains.com/datagrip/")

if __name__ == "__main__":
    main()

