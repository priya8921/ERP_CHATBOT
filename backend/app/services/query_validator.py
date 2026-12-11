"""
SQL Query Validator for Role-Based Access Control

Validates SQL queries to ensure users can only access tables they have permission for.
"""
import re
import structlog
from typing import List, Set, Optional
from uuid import UUID

from app.services.rbac_service import RBACService
from app.core.exceptions import UnauthorizedAccessError

logger = structlog.get_logger(__name__)

# Define table categories
PROCUREMENT_TABLES = {
    "suppliers", "purchase_orders", "purchase_order_items",
    "invoices", "invoice_items", "contracts"
}

SALES_TABLES = {
    "customers", "sales_orders", "sales_order_items",
    "sales_invoices", "sales_invoice_items"
}

SHARED_TABLES = {
    "products", "categories", "departments", "employees"
}

ALL_TABLES = PROCUREMENT_TABLES | SALES_TABLES | SHARED_TABLES


class QueryValidator:
    """Validates SQL queries against user permissions."""
    
    def __init__(self, rbac_service: RBACService):
        """
        Initialize query validator.
        
        Args:
            rbac_service: RBAC service instance for permission checking
        """
        self.rbac_service = rbac_service
    
    def extract_table_names(self, sql: str) -> Set[str]:
        """
        Extract table names from SQL query.
        
        Handles:
        - FROM clauses (with or without aliases)
        - JOIN clauses (INNER JOIN, LEFT JOIN, RIGHT JOIN, FULL JOIN) with or without aliases
        - UPDATE statements
        - INSERT INTO statements
        - DELETE FROM statements
        
        Args:
            sql: SQL query string
            
        Returns:
            Set of table names found in the query (only valid table names from ALL_TABLES)
        """
        sql_upper = sql.upper()
        table_names = set()
        
        # Normalize whitespace
        sql_normalized = re.sub(r'\s+', ' ', sql_upper)
        
        # Pattern to match table names after FROM, JOIN, UPDATE, INSERT INTO, DELETE FROM
        # These patterns capture the table name before any alias
        # Handles: "FROM table_name", "FROM table_name alias", "FROM table_name AS alias"
        # Also handles schema prefixes: "FROM schema.table_name alias"
        patterns = [
            # FROM clause: matches table_name before optional alias
            # Examples: "FROM purchase_orders", "FROM purchase_orders po", "FROM purchase_orders AS po"
            r'\bFROM\s+([a-z_][a-z0-9_]*(?:\.[a-z_][a-z0-9_]*)?)(?:\s+(?:AS\s+)?[a-z_][a-z0-9_]*)?(?:\s|$|,|WHERE|GROUP|ORDER|HAVING|LIMIT)',
            # JOIN clauses: matches table_name before optional alias
            r'\bJOIN\s+([a-z_][a-z0-9_]*(?:\.[a-z_][a-z0-9_]*)?)(?:\s+(?:AS\s+)?[a-z_][a-z0-9_]*)?(?:\s|$|ON|WHERE|GROUP|ORDER|HAVING|LIMIT)',
            r'\bINNER\s+JOIN\s+([a-z_][a-z0-9_]*(?:\.[a-z_][a-z0-9_]*)?)(?:\s+(?:AS\s+)?[a-z_][a-z0-9_]*)?(?:\s|$|ON|WHERE|GROUP|ORDER|HAVING|LIMIT)',
            r'\bLEFT\s+JOIN\s+([a-z_][a-z0-9_]*(?:\.[a-z_][a-z0-9_]*)?)(?:\s+(?:AS\s+)?[a-z_][a-z0-9_]*)?(?:\s|$|ON|WHERE|GROUP|ORDER|HAVING|LIMIT)',
            r'\bRIGHT\s+JOIN\s+([a-z_][a-z0-9_]*(?:\.[a-z_][a-z0-9_]*)?)(?:\s+(?:AS\s+)?[a-z_][a-z0-9_]*)?(?:\s|$|ON|WHERE|GROUP|ORDER|HAVING|LIMIT)',
            r'\bFULL\s+JOIN\s+([a-z_][a-z0-9_]*(?:\.[a-z_][a-z0-9_]*)?)(?:\s+(?:AS\s+)?[a-z_][a-z0-9_]*)?(?:\s|$|ON|WHERE|GROUP|ORDER|HAVING|LIMIT)',
            # UPDATE, INSERT INTO, DELETE FROM (these typically don't have aliases)
            r'\bUPDATE\s+([a-z_][a-z0-9_]*(?:\.[a-z_][a-z0-9_]*)?)(?:\s|$|SET)',
            r'\bINSERT\s+INTO\s+([a-z_][a-z0-9_]*(?:\.[a-z_][a-z0-9_]*)?)(?:\s|$|\()',
            r'\bDELETE\s+FROM\s+([a-z_][a-z0-9_]*(?:\.[a-z_][a-z0-9_]*)?)(?:\s|$|WHERE)',
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, sql_normalized, re.IGNORECASE)
            for match in matches:
                table_name = match.group(1).lower()
                # Remove schema prefix if present (e.g., "schema.table" -> "table")
                if '.' in table_name:
                    table_name = table_name.split('.')[-1]
                # Only add if it's a valid table name (not an alias or other SQL token)
                if table_name in ALL_TABLES:
                    table_names.add(table_name)
        
        return table_names
    
    async def validate_query(self, sql: str, user_id: UUID) -> None:
        """
        Validate that a SQL query only accesses tables the user has permission for.
        
        Args:
            sql: SQL query to validate
            user_id: User ID making the query
            
        Raises:
            UnauthorizedAccessError: If user tries to access forbidden tables
        """
        # Admin has access to all tables
        is_admin = await self.rbac_service.is_admin(user_id)
        if is_admin:
            logger.debug("admin_query_validation_skipped", user_id=str(user_id))
            return
        
        # Extract table names from query
        accessed_tables = self.extract_table_names(sql)
        
        if not accessed_tables:
            # No tables found - might be a system query, allow it
            logger.debug("no_tables_found_in_query", user_id=str(user_id))
            return
        
        # Get accessible tables for user
        accessible_tables = await self.rbac_service.get_accessible_tables(user_id)
        accessible_tables_set = set(accessible_tables)
        
        # Check for unauthorized table access
        unauthorized_tables = accessed_tables - accessible_tables_set
        
        if unauthorized_tables:
            # Determine which data type is being accessed
            is_procurement = any(table in PROCUREMENT_TABLES for table in unauthorized_tables)
            is_sales = any(table in SALES_TABLES for table in unauthorized_tables)
            
            if is_procurement:
                error_msg = f"Access denied: You do not have permission to access procurement data. Forbidden tables: {', '.join(unauthorized_tables)}"
            elif is_sales:
                error_msg = f"Access denied: You do not have permission to access sales data. Forbidden tables: {', '.join(unauthorized_tables)}"
            else:
                error_msg = f"Access denied: You do not have permission to access these tables: {', '.join(unauthorized_tables)}"
            
            logger.warning(
                "unauthorized_table_access",
                user_id=str(user_id),
                unauthorized_tables=list(unauthorized_tables),
                accessed_tables=list(accessed_tables),
                accessible_tables=accessible_tables
            )
            
            raise UnauthorizedAccessError(
                message=error_msg,
                resource=f"tables: {', '.join(unauthorized_tables)}"
            )
        
        logger.debug(
            "query_validation_passed",
            user_id=str(user_id),
            accessed_tables=list(accessed_tables)
        )

