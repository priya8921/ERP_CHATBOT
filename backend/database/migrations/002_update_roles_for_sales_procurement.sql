-- Migration: Update Roles for Sales and Procurement Access Control
-- Description: Replaces existing roles with admin, sales_manager, procurement_manager
--              and adds data access permissions

-- 1. Update existing roles (keep admin, replace manager and analyst)
-- First, update role names
UPDATE roles SET role_name = 'sales_manager', description = 'Sales Manager with access to sales data only' WHERE role_name = 'manager';
UPDATE roles SET role_name = 'procurement_manager', description = 'Procurement Manager with access to procurement data only' WHERE role_name = 'analyst';

-- If manager or analyst don't exist, create them
INSERT INTO roles (role_name, description) VALUES
    ('sales_manager', 'Sales Manager with access to sales data only'),
    ('procurement_manager', 'Procurement Manager with access to procurement data only')
ON CONFLICT (role_name) DO NOTHING;

-- Ensure admin role exists
INSERT INTO roles (role_name, description) VALUES
    ('admin', 'Administrator with full access to all features')
ON CONFLICT (role_name) DO UPDATE SET description = 'Administrator with full access to all features';

-- 2. Add new permissions for data access
INSERT INTO permissions (permission_name, resource, action, description) VALUES
    ('access_sales_data', 'sales', 'read', 'Access to sales-related data (customers, sales_orders, sales_invoices)'),
    ('access_procurement_data', 'procurement', 'read', 'Access to procurement-related data (suppliers, purchase_orders, invoices, contracts)')
ON CONFLICT (permission_name) DO NOTHING;

-- 3. Get role IDs for mapping
DO $$
DECLARE
    admin_role_id UUID;
    sales_manager_role_id UUID;
    procurement_manager_role_id UUID;
    access_sales_permission_id UUID;
    access_procurement_permission_id UUID;
    query_data_permission_id UUID;
    view_dashboard_permission_id UUID;
    view_metrics_permission_id UUID;
    view_reports_permission_id UUID;
    export_data_permission_id UUID;
BEGIN
    -- Get role IDs
    SELECT role_id INTO admin_role_id FROM roles WHERE role_name = 'admin';
    SELECT role_id INTO sales_manager_role_id FROM roles WHERE role_name = 'sales_manager';
    SELECT role_id INTO procurement_manager_role_id FROM roles WHERE role_name = 'procurement_manager';
    
    -- Get permission IDs
    SELECT permission_id INTO access_sales_permission_id FROM permissions WHERE permission_name = 'access_sales_data';
    SELECT permission_id INTO access_procurement_permission_id FROM permissions WHERE permission_name = 'access_procurement_data';
    SELECT permission_id INTO query_data_permission_id FROM permissions WHERE permission_name = 'query_data';
    SELECT permission_id INTO view_dashboard_permission_id FROM permissions WHERE permission_name = 'view_dashboard';
    SELECT permission_id INTO view_metrics_permission_id FROM permissions WHERE permission_name = 'view_metrics';
    SELECT permission_id INTO view_reports_permission_id FROM permissions WHERE permission_name = 'view_reports';
    SELECT permission_id INTO export_data_permission_id FROM permissions WHERE permission_name = 'export_data';
    
    -- Clear existing role permissions (we'll reassign them)
    DELETE FROM role_permissions WHERE role_id IN (admin_role_id, sales_manager_role_id, procurement_manager_role_id);
    
    -- Admin: All permissions
    INSERT INTO role_permissions (role_id, permission_id)
    SELECT admin_role_id, permission_id FROM permissions
    ON CONFLICT DO NOTHING;
    
    -- Sales Manager: Sales data access + general query permissions
    INSERT INTO role_permissions (role_id, permission_id) VALUES
        (sales_manager_role_id, access_sales_permission_id),
        (sales_manager_role_id, query_data_permission_id),
        (sales_manager_role_id, view_dashboard_permission_id),
        (sales_manager_role_id, view_metrics_permission_id),
        (sales_manager_role_id, view_reports_permission_id),
        (sales_manager_role_id, export_data_permission_id)
    ON CONFLICT DO NOTHING;
    
    -- Procurement Manager: Procurement data access + general query permissions
    INSERT INTO role_permissions (role_id, permission_id) VALUES
        (procurement_manager_role_id, access_procurement_permission_id),
        (procurement_manager_role_id, query_data_permission_id),
        (procurement_manager_role_id, view_dashboard_permission_id),
        (procurement_manager_role_id, view_metrics_permission_id),
        (procurement_manager_role_id, view_reports_permission_id),
        (procurement_manager_role_id, export_data_permission_id)
    ON CONFLICT DO NOTHING;
END $$;

-- 4. Update any existing users with old roles to new roles
-- Map manager -> sales_manager and analyst -> procurement_manager
UPDATE users 
SET role_id = (SELECT role_id FROM roles WHERE role_name = 'sales_manager')
WHERE role_id = (SELECT role_id FROM roles WHERE role_name = 'manager')
  AND (SELECT COUNT(*) FROM roles WHERE role_name = 'manager') > 0;

UPDATE users 
SET role_id = (SELECT role_id FROM roles WHERE role_name = 'procurement_manager')
WHERE role_id = (SELECT role_id FROM roles WHERE role_name = 'analyst')
  AND (SELECT COUNT(*) FROM roles WHERE role_name = 'analyst') > 0;

-- Note: This migration preserves existing users and their role assignments
-- while updating the role structure to support sales/procurement data isolation

