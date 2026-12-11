"""
RBAC (Role-Based Access Control) service for permission checking.
"""
import structlog
from typing import Optional, List, Dict, Any
from uuid import UUID
import asyncpg

logger = structlog.get_logger(__name__)


class RBACService:
    """Service for role-based access control."""
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
    
    async def check_permission(self, user_id: UUID, permission: str) -> bool:
        """Check if a user has a specific permission."""
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT COUNT(*) as count
                    FROM users u
                    JOIN roles r ON u.role_id = r.role_id
                    JOIN role_permissions rp ON r.role_id = rp.role_id
                    JOIN permissions p ON rp.permission_id = p.permission_id
                    WHERE u.user_id = $1 
                      AND u.is_active = TRUE
                      AND p.permission_name = $2
                    """,
                    user_id,
                    permission
                )
                
                return row['count'] > 0 if row else False
        except Exception as e:
            logger.error("check_permission_failed", user_id=str(user_id), permission=permission, error=str(e))
            return False
    
    async def has_role(self, user_id: UUID, role_name: str) -> bool:
        """Check if a user has a specific role."""
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT COUNT(*) as count
                    FROM users u
                    JOIN roles r ON u.role_id = r.role_id
                    WHERE u.user_id = $1 
                      AND u.is_active = TRUE
                      AND r.role_name = $2
                    """,
                    user_id,
                    role_name
                )
                
                return row['count'] > 0 if row else False
        except Exception as e:
            logger.error("has_role_failed", user_id=str(user_id), role_name=role_name, error=str(e))
            return False
    
    async def get_user_role(self, user_id: UUID) -> Optional[Dict[str, Any]]:
        """Get the role of a user."""
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT r.role_id, r.role_name, r.description, r.created_at
                    FROM users u
                    JOIN roles r ON u.role_id = r.role_id
                    WHERE u.user_id = $1 AND u.is_active = TRUE
                    """,
                    user_id
                )
                
                if row:
                    return dict(row)
                return None
        except Exception as e:
            logger.error("get_user_role_failed", user_id=str(user_id), error=str(e))
            return None
    
    async def get_role_permissions(self, role_id: UUID) -> List[Dict[str, Any]]:
        """Get all permissions for a role."""
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT p.permission_id, p.permission_name, p.resource, p.action, p.description
                    FROM role_permissions rp
                    JOIN permissions p ON rp.permission_id = p.permission_id
                    WHERE rp.role_id = $1
                    ORDER BY p.resource, p.action
                    """,
                    role_id
                )
                
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error("get_role_permissions_failed", role_id=str(role_id), error=str(e))
            return []
    
    async def get_user_permissions(self, user_id: UUID) -> List[str]:
        """Get all permission names for a user."""
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT DISTINCT p.permission_name
                    FROM users u
                    JOIN roles r ON u.role_id = r.role_id
                    JOIN role_permissions rp ON r.role_id = rp.role_id
                    JOIN permissions p ON rp.permission_id = p.permission_id
                    WHERE u.user_id = $1 AND u.is_active = TRUE
                    ORDER BY p.permission_name
                    """,
                    user_id
                )
                
                return [row['permission_name'] for row in rows]
        except Exception as e:
            logger.error("get_user_permissions_failed", user_id=str(user_id), error=str(e))
            return []
    
    async def check_multiple_permissions(self, user_id: UUID, permissions: List[str], require_all: bool = False) -> bool:
        """Check if a user has multiple permissions.
        
        Args:
            user_id: The user ID to check
            permissions: List of permission names to check
            require_all: If True, user must have all permissions. If False, user needs at least one.
        
        Returns:
            True if the user has the required permissions, False otherwise
        """
        if not permissions:
            return True
        
        user_permissions = await self.get_user_permissions(user_id)
        
        if require_all:
            # User must have all permissions
            return all(perm in user_permissions for perm in permissions)
        else:
            # User needs at least one permission
            return any(perm in user_permissions for perm in permissions)
    
    async def is_admin(self, user_id: UUID) -> bool:
        """Check if a user is an admin."""
        return await self.has_role(user_id, "admin")
    
    async def is_sales_manager(self, user_id: UUID) -> bool:
        """Check if a user is a sales manager."""
        return await self.has_role(user_id, "sales_manager")
    
    async def is_procurement_manager(self, user_id: UUID) -> bool:
        """Check if a user is a procurement manager."""
        return await self.has_role(user_id, "procurement_manager")
    
    async def check_data_access(self, user_id: UUID, data_type: str) -> bool:
        """Check if a user has access to a specific data type.
        
        Args:
            user_id: The user ID to check
            data_type: Type of data ('sales' or 'procurement')
            
        Returns:
            True if the user has access to that data type, False otherwise
        """
        if data_type == "sales":
            # Admin and sales_manager have access
            is_admin_user = await self.is_admin(user_id)
            if is_admin_user:
                return True
            return await self.check_permission(user_id, "access_sales_data")
        elif data_type == "procurement":
            # Admin and procurement_manager have access
            is_admin_user = await self.is_admin(user_id)
            if is_admin_user:
                return True
            return await self.check_permission(user_id, "access_procurement_data")
        else:
            logger.warning("unknown_data_type", data_type=data_type, user_id=str(user_id))
            return False
    
    async def get_accessible_tables(self, user_id: UUID) -> List[str]:
        """Get list of table names the user can access based on their role.
        
        Args:
            user_id: The user ID to check
            
        Returns:
            List of table names the user can access
        """
        # Shared tables that all roles can access (read-only for managers)
        shared_tables = ["products", "categories", "departments", "employees"]
        
        # Admin has access to all tables
        if await self.is_admin(user_id):
            return [
                # Procurement tables
                "suppliers", "purchase_orders", "purchase_order_items", 
                "invoices", "invoice_items", "contracts",
                # Sales tables
                "customers", "sales_orders", "sales_order_items",
                "sales_invoices", "sales_invoice_items",
                # Shared tables
                *shared_tables
            ]
        
        # Sales manager has access to sales tables + shared tables
        if await self.is_sales_manager(user_id):
            return [
                "customers", "sales_orders", "sales_order_items",
                "sales_invoices", "sales_invoice_items",
                *shared_tables
            ]
        
        # Procurement manager has access to procurement tables + shared tables
        if await self.is_procurement_manager(user_id):
            return [
                "suppliers", "purchase_orders", "purchase_order_items",
                "invoices", "invoice_items", "contracts",
                *shared_tables
            ]
        
        # Default: only shared tables
        return shared_tables

