-- ==========================================
-- MIGRATION: Add Sales Tables and Integrate with Procurement
-- ==========================================
-- This migration adds sales functionality and connects it with existing procurement data
-- through product hierarchy (raw materials → finished products)

BEGIN;

-- ==========================================
-- STEP 1: Enhance PRODUCTS Table
-- ==========================================

-- Add product classification
ALTER TABLE products ADD COLUMN IF NOT EXISTS product_type VARCHAR(50) DEFAULT 'Raw Material';
COMMENT ON COLUMN products.product_type IS 'Values: Raw Material, Finished Product';

-- Add link to finished product (for raw materials)
ALTER TABLE products ADD COLUMN IF NOT EXISTS finished_good_id UUID REFERENCES products(product_id);
COMMENT ON COLUMN products.finished_good_id IS 'For raw materials: links to finished product. NULL for finished products.';

-- Add constraint: Finished products cannot reference themselves
ALTER TABLE products DROP CONSTRAINT IF EXISTS chk_finished_product_self_reference;
ALTER TABLE products ADD CONSTRAINT chk_finished_product_self_reference 
    CHECK (
        (product_type = 'Finished Product' AND finished_good_id IS NULL) 
        OR 
        (product_type = 'Raw Material' AND finished_good_id IS NOT NULL)
    );

-- Add indexes for performance
CREATE INDEX IF NOT EXISTS idx_products_finished_good_id ON products(finished_good_id);
CREATE INDEX IF NOT EXISTS idx_products_product_type ON products(product_type);

-- ==========================================
-- STEP 2: Enhance PROCUREMENT Tables
-- ==========================================

-- Add finished_good_id to purchase_order_items (tracks which finished product this procurement supports)
ALTER TABLE purchase_order_items ADD COLUMN IF NOT EXISTS finished_good_id UUID REFERENCES products(product_id);
COMMENT ON COLUMN purchase_order_items.finished_good_id IS 'Links raw material procurement to the finished product it will be used for';

-- Add finished_good_id to invoice_items (for tracking)
ALTER TABLE invoice_items ADD COLUMN IF NOT EXISTS finished_good_id UUID REFERENCES products(product_id);
COMMENT ON COLUMN invoice_items.finished_good_id IS 'Links raw material invoice to the finished product it supports';

-- Add indexes
CREATE INDEX IF NOT EXISTS idx_purchase_order_items_finished_good_id ON purchase_order_items(finished_good_id);
CREATE INDEX IF NOT EXISTS idx_invoice_items_finished_good_id ON invoice_items(finished_good_id);

-- ==========================================
-- STEP 3: Create SALES Tables
-- ==========================================

-- 11. CUSTOMERS
CREATE TABLE IF NOT EXISTS customers (
    customer_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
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
    customer_type VARCHAR(50), -- 'Retail', 'Wholesale', 'B2B', 'OEM'
    credit_limit DECIMAL(15, 2),
    payment_terms VARCHAR(50),
    status VARCHAR(20) DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE customers IS 'Customer master data for sales';
COMMENT ON COLUMN customers.customer_type IS 'Customer classification: Retail, Wholesale, B2B, OEM';

-- 12. SALES_ORDERS
CREATE TABLE IF NOT EXISTS sales_orders (
    so_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    so_number VARCHAR(50) UNIQUE NOT NULL,
    customer_id UUID REFERENCES customers(customer_id),
    order_date DATE NOT NULL,
    required_date DATE,
    shipped_date DATE,
    status VARCHAR(50) NOT NULL, -- 'Pending', 'Confirmed', 'Shipped', 'Delivered', 'Cancelled'
    sales_rep_id UUID REFERENCES employees(employee_id),
    total_amount DECIMAL(15, 2) DEFAULT 0,
    discount_amount DECIMAL(15, 2) DEFAULT 0,
    tax_amount DECIMAL(15, 2) DEFAULT 0,
    shipping_cost DECIMAL(15, 2) DEFAULT 0,
    grand_total DECIMAL(15, 2) DEFAULT 0,
    currency VARCHAR(3) DEFAULT 'USD',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE sales_orders IS 'Sales orders from customers';
COMMENT ON COLUMN sales_orders.status IS 'Order status: Pending, Confirmed, Shipped, Delivered, Cancelled';

-- 13. SALES_ORDER_ITEMS
CREATE TABLE IF NOT EXISTS sales_order_items (
    so_item_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    so_id UUID REFERENCES sales_orders(so_id) ON DELETE CASCADE,
    product_id UUID REFERENCES products(product_id),
    quantity INTEGER NOT NULL,
    unit_price DECIMAL(15, 2) NOT NULL,
    discount_percent DECIMAL(5, 2) DEFAULT 0,
    line_total DECIMAL(15, 2) NOT NULL,
    status VARCHAR(50), -- 'Pending', 'Allocated', 'Shipped'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE sales_order_items IS 'Line items for sales orders';
COMMENT ON COLUMN sales_order_items.status IS 'Item status: Pending, Allocated, Shipped';

-- Add constraint: Only finished products can be sold
ALTER TABLE sales_order_items DROP CONSTRAINT IF EXISTS chk_sales_finished_product;
ALTER TABLE sales_order_items ADD CONSTRAINT chk_sales_finished_product CHECK (
    EXISTS (
        SELECT 1 FROM products 
        WHERE products.product_id = sales_order_items.product_id 
        AND products.product_type = 'Finished Product'
    )
);

-- 14. SALES_INVOICES
CREATE TABLE IF NOT EXISTS sales_invoices (
    sales_invoice_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    invoice_number VARCHAR(50) UNIQUE NOT NULL,
    customer_id UUID REFERENCES customers(customer_id),
    so_id UUID REFERENCES sales_orders(so_id),
    invoice_date DATE NOT NULL,
    due_date DATE NOT NULL,
    total_amount DECIMAL(15, 2) NOT NULL,
    amount_paid DECIMAL(15, 2) DEFAULT 0,
    status VARCHAR(50) NOT NULL, -- 'Draft', 'Sent', 'Paid', 'Overdue', 'Cancelled'
    payment_method VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE sales_invoices IS 'Invoices sent to customers';
COMMENT ON COLUMN sales_invoices.status IS 'Invoice status: Draft, Sent, Paid, Overdue, Cancelled';

-- 15. SALES_INVOICE_ITEMS
CREATE TABLE IF NOT EXISTS sales_invoice_items (
    sales_invoice_item_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    sales_invoice_id UUID REFERENCES sales_invoices(sales_invoice_id) ON DELETE CASCADE,
    so_item_id UUID REFERENCES sales_order_items(so_item_id),
    product_id UUID REFERENCES products(product_id),
    quantity INTEGER NOT NULL,
    unit_price DECIMAL(15, 2) NOT NULL,
    line_total DECIMAL(15, 2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE sales_invoice_items IS 'Line items for sales invoices';

-- ==========================================
-- STEP 4: Create Indexes for Performance
-- ==========================================

-- Customer indexes
CREATE INDEX IF NOT EXISTS idx_customers_customer_type ON customers(customer_type);
CREATE INDEX IF NOT EXISTS idx_customers_status ON customers(status);

-- Sales order indexes
CREATE INDEX IF NOT EXISTS idx_sales_orders_customer_id ON sales_orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_sales_orders_order_date ON sales_orders(order_date);
CREATE INDEX IF NOT EXISTS idx_sales_orders_status ON sales_orders(status);
CREATE INDEX IF NOT EXISTS idx_sales_orders_sales_rep_id ON sales_orders(sales_rep_id);

-- Sales order items indexes
CREATE INDEX IF NOT EXISTS idx_sales_order_items_product_id ON sales_order_items(product_id);
CREATE INDEX IF NOT EXISTS idx_sales_order_items_so_id ON sales_order_items(so_id);
CREATE INDEX IF NOT EXISTS idx_sales_order_items_status ON sales_order_items(status);

-- Sales invoice indexes
CREATE INDEX IF NOT EXISTS idx_sales_invoices_customer_id ON sales_invoices(customer_id);
CREATE INDEX IF NOT EXISTS idx_sales_invoices_so_id ON sales_invoices(so_id);
CREATE INDEX IF NOT EXISTS idx_sales_invoices_status ON sales_invoices(status);
CREATE INDEX IF NOT EXISTS idx_sales_invoices_invoice_date ON sales_invoices(invoice_date);

-- Sales invoice items indexes
CREATE INDEX IF NOT EXISTS idx_sales_invoice_items_product_id ON sales_invoice_items(product_id);
CREATE INDEX IF NOT EXISTS idx_sales_invoice_items_sales_invoice_id ON sales_invoice_items(sales_invoice_id);

COMMIT;

-- ==========================================
-- VERIFICATION QUERIES
-- ==========================================

-- Check if tables were created
SELECT table_name 
FROM information_schema.tables 
WHERE table_schema = 'public' 
AND table_name IN ('customers', 'sales_orders', 'sales_order_items', 'sales_invoices', 'sales_invoice_items')
ORDER BY table_name;

-- Check if columns were added
SELECT column_name, data_type 
FROM information_schema.columns 
WHERE table_name = 'products' 
AND column_name IN ('product_type', 'finished_good_id');

