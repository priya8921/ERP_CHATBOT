-- Migration: Add Authentication and RBAC Tables
-- Description: Creates users, roles, permissions, and related tables for RBAC system

-- Enable UUID extension (if not already enabled)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. ROLES TABLE
CREATE TABLE IF NOT EXISTS roles (
    role_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    role_name VARCHAR(50) UNIQUE NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. PERMISSIONS TABLE
CREATE TABLE IF NOT EXISTS permissions (
    permission_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    permission_name VARCHAR(100) UNIQUE NOT NULL,
    resource VARCHAR(50) NOT NULL,
    action VARCHAR(50) NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. USERS TABLE
CREATE TABLE IF NOT EXISTS users (
    user_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    role_id UUID REFERENCES roles(role_id) ON DELETE SET NULL,
    is_active BOOLEAN DEFAULT TRUE,
    last_login TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. ROLE_PERMISSIONS TABLE (Many-to-Many)
CREATE TABLE IF NOT EXISTS role_permissions (
    role_id UUID REFERENCES roles(role_id) ON DELETE CASCADE,
    permission_id UUID REFERENCES permissions(permission_id) ON DELETE CASCADE,
    PRIMARY KEY (role_id, permission_id)
);

-- 5. SESSIONS TABLE (for session tracking)
CREATE TABLE IF NOT EXISTS sessions (
    session_id VARCHAR(255) PRIMARY KEY,
    user_id UUID REFERENCES users(user_id) ON DELETE CASCADE,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_role_id ON users(role_id);
CREATE INDEX IF NOT EXISTS idx_users_is_active ON users(is_active);
CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_expires_at ON sessions(expires_at);
CREATE INDEX IF NOT EXISTS idx_role_permissions_role_id ON role_permissions(role_id);
CREATE INDEX IF NOT EXISTS idx_role_permissions_permission_id ON role_permissions(permission_id);

-- Insert default roles
INSERT INTO roles (role_name, description) VALUES
    ('admin', 'Administrator with full access to all features'),
    ('manager', 'Manager with view and limited write access'),
    ('analyst', 'Analyst with read-only access to queries and reports')
ON CONFLICT (role_name) DO NOTHING;

-- Insert default permissions
INSERT INTO permissions (permission_name, resource, action, description) VALUES
    -- Dashboard permissions
    ('view_dashboard', 'dashboard', 'read', 'View dashboard metrics and summaries'),
    
    -- Chat/Query permissions
    ('query_data', 'chat', 'read', 'Query data using the chatbot'),
    
    -- Metrics permissions
    ('view_metrics', 'metrics', 'read', 'View metrics and analytics'),
    
    -- Reports permissions
    ('view_reports', 'reports', 'read', 'View reports'),
    ('export_data', 'reports', 'read', 'Export data to CSV/PDF'),
    
    -- User management permissions
    ('view_users', 'users', 'read', 'View list of users'),
    ('create_users', 'users', 'write', 'Create new users'),
    ('update_users', 'users', 'write', 'Update user information'),
    ('delete_users', 'users', 'delete', 'Deactivate users'),
    
    -- System permissions
    ('manage_system', 'system', 'write', 'Manage system settings')
ON CONFLICT (permission_name) DO NOTHING;

-- Get role IDs for mapping (using subqueries)
DO $$
DECLARE
    admin_role_id UUID;
    manager_role_id UUID;
    analyst_role_id UUID;
BEGIN
    -- Get role IDs
    SELECT role_id INTO admin_role_id FROM roles WHERE role_name = 'admin';
    SELECT role_id INTO manager_role_id FROM roles WHERE role_name = 'manager';
    SELECT role_id INTO analyst_role_id FROM roles WHERE role_name = 'analyst';
    
    -- Admin: All permissions
    INSERT INTO role_permissions (role_id, permission_id)
    SELECT admin_role_id, permission_id FROM permissions
    ON CONFLICT DO NOTHING;
    
    -- Manager: View and query permissions
    INSERT INTO role_permissions (role_id, permission_id)
    SELECT manager_role_id, permission_id FROM permissions
    WHERE permission_name IN (
        'view_dashboard',
        'query_data',
        'view_metrics',
        'view_reports',
        'export_data',
        'view_users'
    )
    ON CONFLICT DO NOTHING;
    
    -- Analyst: Read-only permissions
    INSERT INTO role_permissions (role_id, permission_id)
    SELECT analyst_role_id, permission_id FROM permissions
    WHERE permission_name IN (
        'query_data',
        'view_metrics',
        'view_reports',
        'export_data'
    )
    ON CONFLICT DO NOTHING;
END $$;

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger for users table
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Note: Default admin user will be created by a Python script using the DEFAULT_ADMIN_PASSWORD env var
-- This ensures the password is properly hashed with bcrypt

