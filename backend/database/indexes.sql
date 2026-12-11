-- Performance Indexes for Faster Queries
-- These indexes optimize common query patterns and prevent timeouts

-- ==========================================
-- PROCUREMENT TABLE INDEXES
-- ==========================================

-- Purchase Orders - Most frequently queried
CREATE INDEX IF NOT EXISTS idx_po_order_date ON purchase_orders(order_date);
CREATE INDEX IF NOT EXISTS idx_po_supplier_id ON purchase_orders(supplier_id);
CREATE INDEX IF NOT EXISTS idx_po_status ON purchase_orders(status);
CREATE INDEX IF NOT EXISTS idx_po_department_id ON purchase_orders(department_id);
CREATE INDEX IF NOT EXISTS idx_po_created_at ON purchase_orders(created_at);
CREATE INDEX IF NOT EXISTS idx_po_total_amount ON purchase_orders(total_amount);

-- Composite index for common filters
CREATE INDEX IF NOT EXISTS idx_po_supplier_status ON purchase_orders(supplier_id, status);
CREATE INDEX IF NOT EXISTS idx_po_date_status ON purchase_orders(order_date, status);

-- Purchase Order Items
CREATE INDEX IF NOT EXISTS idx_po_items_po_id ON purchase_order_items(po_id);
CREATE INDEX IF NOT EXISTS idx_po_items_product_id ON purchase_order_items(product_id);
CREATE INDEX IF NOT EXISTS idx_po_items_finished_good_id ON purchase_order_items(finished_good_id);

-- Suppliers - Common lookups
CREATE INDEX IF NOT EXISTS idx_suppliers_country ON suppliers(country);
CREATE INDEX IF NOT EXISTS idx_suppliers_status ON suppliers(status);
CREATE INDEX IF NOT EXISTS idx_suppliers_rating ON suppliers(rating);
CREATE INDEX IF NOT EXISTS idx_suppliers_supplier_type ON suppliers(supplier_type);

-- Products
CREATE INDEX IF NOT EXISTS idx_products_category_id ON products(category_id);
CREATE INDEX IF NOT EXISTS idx_products_status ON products(status);
CREATE INDEX IF NOT EXISTS idx_products_product_type ON products(product_type);
CREATE INDEX IF NOT EXISTS idx_products_standard_cost ON products(standard_cost);
CREATE INDEX IF NOT EXISTS idx_products_list_price ON products(list_price);

-- Invoices
CREATE INDEX IF NOT EXISTS idx_invoices_supplier_id ON invoices(supplier_id);
CREATE INDEX IF NOT EXISTS idx_invoices_po_id ON invoices(po_id);
CREATE INDEX IF NOT EXISTS idx_invoices_status ON invoices(status);
CREATE INDEX IF NOT EXISTS idx_invoices_invoice_date ON invoices(invoice_date);
CREATE INDEX IF NOT EXISTS idx_invoices_due_date ON invoices(due_date);

-- Invoice Items
CREATE INDEX IF NOT EXISTS idx_invoice_items_invoice_id ON invoice_items(invoice_id);
CREATE INDEX IF NOT EXISTS idx_invoice_items_product_id ON invoice_items(product_id);

-- Contracts
CREATE INDEX IF NOT EXISTS idx_contracts_supplier_id ON contracts(supplier_id);
CREATE INDEX IF NOT EXISTS idx_contracts_status ON contracts(status);
CREATE INDEX IF NOT EXISTS idx_contracts_start_date ON contracts(start_date);
CREATE INDEX IF NOT EXISTS idx_contracts_end_date ON contracts(end_date);

-- ==========================================
-- SALES TABLE INDEXES
-- ==========================================

-- Sales Orders - Most frequently queried
CREATE INDEX IF NOT EXISTS idx_so_customer_id ON sales_orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_so_order_date ON sales_orders(order_date);
CREATE INDEX IF NOT EXISTS idx_so_status ON sales_orders(status);
CREATE INDEX IF NOT EXISTS idx_so_sales_rep_id ON sales_orders(sales_rep_id);
CREATE INDEX IF NOT EXISTS idx_so_created_at ON sales_orders(created_at);
CREATE INDEX IF NOT EXISTS idx_so_total_amount ON sales_orders(total_amount);

-- Composite indexes for common filters
CREATE INDEX IF NOT EXISTS idx_so_customer_status ON sales_orders(customer_id, status);
CREATE INDEX IF NOT EXISTS idx_so_date_status ON sales_orders(order_date, status);

-- Sales Order Items
CREATE INDEX IF NOT EXISTS idx_so_items_so_id ON sales_order_items(so_id);
CREATE INDEX IF NOT EXISTS idx_so_items_product_id ON sales_order_items(product_id);
CREATE INDEX IF NOT EXISTS idx_so_items_status ON sales_order_items(status);

-- Sales Invoices
CREATE INDEX IF NOT EXISTS idx_sales_invoices_customer_id ON sales_invoices(customer_id);
CREATE INDEX IF NOT EXISTS idx_sales_invoices_so_id ON sales_invoices(so_id);
CREATE INDEX IF NOT EXISTS idx_sales_invoices_status ON sales_invoices(status);
CREATE INDEX IF NOT EXISTS idx_sales_invoices_invoice_date ON sales_invoices(invoice_date);
CREATE INDEX IF NOT EXISTS idx_sales_invoices_due_date ON sales_invoices(due_date);

-- Sales Invoice Items
CREATE INDEX IF NOT EXISTS idx_sales_invoice_items_invoice_id ON sales_invoice_items(sales_invoice_id);
CREATE INDEX IF NOT EXISTS idx_sales_invoice_items_product_id ON sales_invoice_items(product_id);

-- Customers
CREATE INDEX IF NOT EXISTS idx_customers_country ON customers(country);
CREATE INDEX IF NOT EXISTS idx_customers_status ON customers(status);
CREATE INDEX IF NOT EXISTS idx_customers_customer_type ON customers(customer_type);

-- ==========================================
-- SUPPORTING TABLE INDEXES
-- ==========================================

-- Categories
CREATE INDEX IF NOT EXISTS idx_categories_parent_category_id ON categories(parent_category_id);

-- Departments
CREATE INDEX IF NOT EXISTS idx_departments_cost_center ON departments(cost_center);

-- Employees
CREATE INDEX IF NOT EXISTS idx_employees_department_id ON employees(department_id);
CREATE INDEX IF NOT EXISTS idx_employees_status ON employees(status);

-- ==========================================
-- ANALYZE TABLES FOR OPTIMIZER
-- ==========================================

-- Update statistics for query planner
ANALYZE purchase_orders;
ANALYZE purchase_order_items;
ANALYZE sales_orders;
ANALYZE sales_order_items;
ANALYZE suppliers;
ANALYZE customers;
ANALYZE products;
ANALYZE invoices;
ANALYZE sales_invoices;

