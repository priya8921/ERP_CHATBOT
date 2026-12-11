"""
Role-based table access check for generated SQL.

`sql_safety.validate_readonly_sql` already restricts every query to the business tables.
This layer narrows that further to the tables the user's role may read.
"""
from typing import Set
from uuid import UUID

import structlog

from app.core.exceptions import UnauthorizedAccessError
from app.services.rbac_service import RBACService
from app.services.sql_safety import (
    ALLOWED_TABLES,
    PROCUREMENT_TABLES,
    SALES_TABLES,
    SHARED_TABLES,
    extract_tables,
)

logger = structlog.get_logger(__name__)

# Kept for backwards compatibility with older imports
ALL_TABLES = ALLOWED_TABLES

__all__ = ["QueryValidator", "PROCUREMENT_TABLES", "SALES_TABLES", "SHARED_TABLES", "ALL_TABLES"]


class QueryValidator:
    """Validates SQL queries against user permissions."""

    def __init__(self, rbac_service: RBACService):
        self.rbac_service = rbac_service

    def extract_table_names(self, sql: str) -> Set[str]:
        return extract_tables(sql)

    async def validate_query(self, sql: str, user_id: UUID) -> None:
        """
        Raise UnauthorizedAccessError if the query touches a table outside the user's role.
        """
        if await self.rbac_service.is_admin(user_id):
            return

        accessed = extract_tables(sql)
        accessible = set(await self.rbac_service.get_accessible_tables(user_id))
        forbidden = accessed - accessible
        if not forbidden:
            return

        names = ", ".join(sorted(forbidden))
        if forbidden & PROCUREMENT_TABLES:
            message = f"Access denied: You do not have permission to access procurement data. Forbidden tables: {names}"
        elif forbidden & SALES_TABLES:
            message = f"Access denied: You do not have permission to access sales data. Forbidden tables: {names}"
        else:
            message = f"Access denied: You do not have permission to access tables: {names}"

        logger.warning("unauthorized_table_access", user_id=str(user_id), tables=sorted(forbidden))
        raise UnauthorizedAccessError(message=message, resource=names)
