"""
Train Vanna on database schema and sample queries.

This script should be run once to train Vanna on:
1. Database schema (tables, columns, relationships)
2. Sample queries (natural language + SQL pairs)
"""
import os
import sys
import asyncio
import asyncpg
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.config import get_settings

# Import Vanna (using legacy API for Vanna 2.0)
try:
    from vanna.legacy.openai import OpenAI_Chat
    from vanna.legacy.chromadb import ChromaDB_VectorStore
    import vanna
    VANNA_AVAILABLE = True
except ImportError as e:
    print(f"ERROR: Vanna not installed. Run: pip install vanna chromadb")
    print(f"Import error: {e}")
    sys.exit(1)


async def train_vanna():
    """
    Train Vanna on database schema and sample queries.
    """
    settings = get_settings()
    
    # Initialize Vanna
    chromadb_path = os.path.join(os.getcwd(), "chromadb")
    os.makedirs(chromadb_path, exist_ok=True)
    
    # Create custom Vanna class that combines OpenAI and ChromaDB
    class MyVanna(OpenAI_Chat, ChromaDB_VectorStore):
        def __init__(self, config=None):
            OpenAI_Chat.__init__(self, config=config)
            ChromaDB_VectorStore.__init__(self, config=config)
    
    vn = MyVanna(config={
        'api_key': settings.openai_api_key,
        'model': settings.openai_model or "gpt-4",
        'path': chromadb_path
    })
    
    # Connect to PostgreSQL
    # Use localhost and mapped port when running locally (outside Docker)
    # Docker service name "postgres" only works inside Docker network
    is_docker = os.getenv("DOCKER_ENV", "false").lower() == "true"
    
    if is_docker:
        # Running inside Docker - use service name
        db_host = settings.database_host or "postgres"
        db_port = settings.database_port or 5432
    else:
        # Running locally - use localhost and mapped port
        db_host = os.getenv("DATABASE_HOST", "localhost")
        db_port = int(os.getenv("DATABASE_PORT", "5434"))  # Mapped port from docker-compose
    
    print(f"Connecting to PostgreSQL at {db_host}:{db_port}...")
    vn.connect_to_postgres(
        host=db_host,
        port=db_port,
        dbname=settings.database_name or "procurement_db",
        user=settings.database_user or "procurement_user",
        password=settings.database_password or "procurement_pass"
    )
    
    print("Training Vanna on database schema...")
    
    # 1. Train on DDL (Database Schema)
    print("  - Adding DDL (database schema)...")
    vn.train(ddl="""
    -- Manufacturing ERP Database Schema
    
    -- PROCUREMENT TABLES
    CREATE TABLE suppliers (
        supplier_id UUID PRIMARY KEY,
        supplier_code VARCHAR(20) UNIQUE NOT NULL,
        company_name VARCHAR(255) NOT NULL,
        contact_name VARCHAR(255),
        email VARCHAR(255),
        phone VARCHAR(50),
        city VARCHAR(100),
        state VARCHAR(100),
        country VARCHAR(100),
        supplier_type VARCHAR(50),
        status VARCHAR(20) DEFAULT 'Active',
        credit_limit DECIMAL(15, 2),
        payment_terms VARCHAR(50),
        rating DECIMAL(3, 2),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE categories (
        category_id UUID PRIMARY KEY,
        category_code VARCHAR(20) UNIQUE NOT NULL,
        category_name VARCHAR(255) NOT NULL,
        parent_category_id UUID REFERENCES categories(category_id),
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE products (
        product_id UUID PRIMARY KEY,
        product_code VARCHAR(50) UNIQUE NOT NULL,
        product_name VARCHAR(255) NOT NULL,
        description TEXT,
        category_id UUID REFERENCES categories(category_id),
        unit_of_measure VARCHAR(20),
        standard_cost DECIMAL(15, 2),
        list_price DECIMAL(15, 2),
        status VARCHAR(20) DEFAULT 'Active',
        product_type VARCHAR(50) DEFAULT 'Raw Material',
        finished_good_id UUID REFERENCES products(product_id),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE departments (
        department_id UUID PRIMARY KEY,
        department_code VARCHAR(20) UNIQUE NOT NULL,
        department_name VARCHAR(255) NOT NULL,
        cost_center VARCHAR(50),
        manager_name VARCHAR(255),
        budget_allocated DECIMAL(15, 2),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE employees (
        employee_id UUID PRIMARY KEY,
        employee_code VARCHAR(20) UNIQUE NOT NULL,
        first_name VARCHAR(100) NOT NULL,
        last_name VARCHAR(100) NOT NULL,
        email VARCHAR(255) UNIQUE NOT NULL,
        phone VARCHAR(50),
        job_title VARCHAR(255),
        department_id UUID REFERENCES departments(department_id),
        status VARCHAR(20) DEFAULT 'Active',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE purchase_orders (
        po_id UUID PRIMARY KEY,
        po_number VARCHAR(50) UNIQUE NOT NULL,
        supplier_id UUID REFERENCES suppliers(supplier_id),
        department_id UUID REFERENCES departments(department_id),
        requested_by UUID REFERENCES employees(employee_id),
        order_date DATE NOT NULL,
        expected_delivery_date DATE,
        status VARCHAR(50) NOT NULL,
        total_amount DECIMAL(15, 2) DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE purchase_order_items (
        po_item_id UUID PRIMARY KEY,
        po_id UUID REFERENCES purchase_orders(po_id) ON DELETE CASCADE,
        product_id UUID REFERENCES products(product_id),
        quantity INTEGER NOT NULL,
        unit_price DECIMAL(15, 2) NOT NULL,
        line_total DECIMAL(15, 2) NOT NULL,
        finished_good_id UUID REFERENCES products(product_id),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE invoices (
        invoice_id UUID PRIMARY KEY,
        invoice_number VARCHAR(50) UNIQUE NOT NULL,
        supplier_id UUID REFERENCES suppliers(supplier_id),
        po_id UUID REFERENCES purchase_orders(po_id),
        invoice_date DATE NOT NULL,
        due_date DATE NOT NULL,
        total_amount DECIMAL(15, 2) NOT NULL,
        status VARCHAR(50) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE invoice_items (
        invoice_item_id UUID PRIMARY KEY,
        invoice_id UUID REFERENCES invoices(invoice_id) ON DELETE CASCADE,
        product_id UUID REFERENCES products(product_id),
        quantity INTEGER NOT NULL,
        unit_price DECIMAL(15, 2) NOT NULL,
        line_total DECIMAL(15, 2) NOT NULL,
        finished_good_id UUID REFERENCES products(product_id),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE contracts (
        contract_id UUID PRIMARY KEY,
        contract_number VARCHAR(50) UNIQUE NOT NULL,
        supplier_id UUID REFERENCES suppliers(supplier_id),
        start_date DATE NOT NULL,
        end_date DATE NOT NULL,
        contract_value DECIMAL(15, 2) NOT NULL,
        status VARCHAR(50) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    -- SALES TABLES
    CREATE TABLE customers (
        customer_id UUID PRIMARY KEY,
        customer_code VARCHAR(20) UNIQUE NOT NULL,
        company_name VARCHAR(255) NOT NULL,
        contact_name VARCHAR(255),
        email VARCHAR(255),
        phone VARCHAR(50),
        billing_address TEXT,
        shipping_address TEXT,
        city VARCHAR(100),
        state VARCHAR(100),
        country VARCHAR(100),
        customer_type VARCHAR(50),
        status VARCHAR(20) DEFAULT 'Active',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE sales_orders (
        so_id UUID PRIMARY KEY,
        so_number VARCHAR(50) UNIQUE NOT NULL,
        customer_id UUID REFERENCES customers(customer_id),
        order_date DATE NOT NULL,
        required_date DATE,
        shipped_date DATE,
        status VARCHAR(50) NOT NULL,
        sales_rep_id UUID REFERENCES employees(employee_id),
        total_amount DECIMAL(15, 2) DEFAULT 0,
        discount_amount DECIMAL(15, 2) DEFAULT 0,
        tax_amount DECIMAL(15, 2) DEFAULT 0,
        shipping_cost DECIMAL(15, 2) DEFAULT 0,
        grand_total DECIMAL(15, 2) DEFAULT 0,
        currency VARCHAR(3) DEFAULT 'USD',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE sales_order_items (
        so_item_id UUID PRIMARY KEY,
        so_id UUID REFERENCES sales_orders(so_id) ON DELETE CASCADE,
        product_id UUID REFERENCES products(product_id),
        quantity INTEGER NOT NULL,
        unit_price DECIMAL(15, 2) NOT NULL,
        discount_percent DECIMAL(5, 2) DEFAULT 0,
        line_total DECIMAL(15, 2) NOT NULL,
        status VARCHAR(50),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE sales_invoices (
        sales_invoice_id UUID PRIMARY KEY,
        invoice_number VARCHAR(50) UNIQUE NOT NULL,
        customer_id UUID REFERENCES customers(customer_id),
        so_id UUID REFERENCES sales_orders(so_id),
        invoice_date DATE NOT NULL,
        due_date DATE NOT NULL,
        total_amount DECIMAL(15, 2) NOT NULL,
        amount_paid DECIMAL(15, 2) DEFAULT 0,
        status VARCHAR(50) NOT NULL,
        payment_method VARCHAR(50),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE sales_invoice_items (
        sales_invoice_item_id UUID PRIMARY KEY,
        sales_invoice_id UUID REFERENCES sales_invoices(sales_invoice_id) ON DELETE CASCADE,
        so_item_id UUID REFERENCES sales_order_items(so_item_id),
        product_id UUID REFERENCES products(product_id),
        quantity INTEGER NOT NULL,
        unit_price DECIMAL(15, 2) NOT NULL,
        line_total DECIMAL(15, 2) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    
    # 2. Train on sample queries
    print("  - Adding sample queries...")
    sample_queries = [
        {
            "question": "What are the top 10 suppliers by total spend?",
            "sql": """
            SELECT 
                s.company_name,
                s.country,
                COALESCE(SUM(po.total_amount), 0) + COALESCE(SUM(i.total_amount), 0) as total_spend
            FROM suppliers s
            LEFT JOIN purchase_orders po ON s.supplier_id = po.supplier_id
            LEFT JOIN invoices i ON s.supplier_id = i.supplier_id
            GROUP BY s.supplier_id, s.company_name, s.country
            ORDER BY total_spend DESC
            LIMIT 10
            """
        },
        {
            "question": "Show me total sales by customer for the current month",
            "sql": """
            SELECT 
                c.company_name,
                SUM(si.total_amount) as total_sales
            FROM customers c
            JOIN sales_invoices si ON c.customer_id = si.customer_id
            WHERE EXTRACT(YEAR FROM si.invoice_date) = EXTRACT(YEAR FROM CURRENT_DATE)
              AND EXTRACT(MONTH FROM si.invoice_date) = EXTRACT(MONTH FROM CURRENT_DATE)
            GROUP BY c.customer_id, c.company_name
            ORDER BY total_sales DESC
            """
        },
        {
            "question": "What products have the highest sales revenue?",
            "sql": """
            SELECT 
                p.product_name,
                SUM(sii.line_total) as total_revenue
            FROM products p
            JOIN sales_invoice_items sii ON p.product_id = sii.product_id
            GROUP BY p.product_id, p.product_name
            ORDER BY total_revenue DESC
            LIMIT 10
            """
        },
        {
            "question": "Show me spending by department",
            "sql": """
            SELECT 
                d.department_name,
                SUM(po.total_amount) as total_spend
            FROM departments d
            LEFT JOIN purchase_orders po ON d.department_id = po.department_id
            GROUP BY d.department_id, d.department_name
            ORDER BY total_spend DESC
            """
        },
        {
            "question": "What are the top products by quantity purchased?",
            "sql": """
            SELECT 
                p.product_name,
                SUM(poi.quantity) as total_quantity
            FROM products p
            JOIN purchase_order_items poi ON p.product_id = poi.product_id
            GROUP BY p.product_id, p.product_name
            ORDER BY total_quantity DESC
            LIMIT 10
            """
        },
        {
            "question": "Show me sales by country",
            "sql": """
            SELECT 
                c.country,
                SUM(si.total_amount) as total_sales
            FROM customers c
            JOIN sales_invoices si ON c.customer_id = si.customer_id
            GROUP BY c.country
            ORDER BY total_sales DESC
            """
        },
        {
            "question": "What is the total spend this month?",
            "sql": """
            SELECT 
                COALESCE(SUM(po.total_amount), 0) + COALESCE(SUM(i.total_amount), 0) as total_spend
            FROM purchase_orders po
            FULL OUTER JOIN invoices i ON 1=1
            WHERE (EXTRACT(YEAR FROM po.order_date) = EXTRACT(YEAR FROM CURRENT_DATE)
                   AND EXTRACT(MONTH FROM po.order_date) = EXTRACT(MONTH FROM CURRENT_DATE))
               OR (EXTRACT(YEAR FROM i.invoice_date) = EXTRACT(YEAR FROM CURRENT_DATE)
                   AND EXTRACT(MONTH FROM i.invoice_date) = EXTRACT(MONTH FROM CURRENT_DATE))
            """
        },
        {
            "question": "List all active suppliers",
            "sql": """
            SELECT 
                company_name,
                country,
                supplier_type,
                rating
            FROM suppliers
            WHERE status = 'Active'
            ORDER BY company_name
            """
        },
        {
            "question": "Show me products by category",
            "sql": """
            SELECT 
                cat.category_name,
                COUNT(p.product_id) as product_count
            FROM categories cat
            LEFT JOIN products p ON cat.category_id = p.category_id
            GROUP BY cat.category_id, cat.category_name
            ORDER BY product_count DESC
            """
        },
        {
            "question": "What are the pending purchase orders?",
            "sql": """
            SELECT 
                po.po_number,
                s.company_name as supplier,
                po.order_date,
                po.total_amount,
                po.status
            FROM purchase_orders po
            JOIN suppliers s ON po.supplier_id = s.supplier_id
            WHERE po.status IN ('Pending', 'Confirmed')
            ORDER BY po.order_date DESC
            """
        }
    ]
    
    for sample in sample_queries:
        vn.train(question=sample["question"], sql=sample["sql"])
    
    print(f"  - Added {len(sample_queries)} sample queries")
    
    # 3. Train on documentation (optional - can add more context)
    print("  - Training complete!")
    print(f"\nVanna is now trained and ready to use.")
    print(f"ChromaDB data stored at: {chromadb_path}")


if __name__ == "__main__":
    asyncio.run(train_vanna())

