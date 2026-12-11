"""
Safety checks and execution for LLM-generated SQL.

Every query produced by an LLM (OpenAI or Vanna) must pass `validate_readonly_sql`
and be run through `fetch_readonly`. Two independent layers:

1. Static check (parsed with sqlglot, not regex):
   - exactly one statement, and it is a SELECT / set operation (WITH ... SELECT allowed)
   - no data-modifying or DDL node anywhere in the tree (catches `WITH x AS (DELETE ...)`)
   - only business tables from ALLOWED_TABLES (blocks users, sessions, roles,
     pg_catalog, information_schema, ...)
   - no dangerous functions (file access, sleeps, dblink, query_to_xml, ...)
2. Runtime: executed inside a READ ONLY transaction with a statement timeout and a
   row cap, so even a validator miss cannot write data or run forever.
"""
from typing import Any, Dict, List, Set

import asyncpg
import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

from app.core.exceptions import SQLValidationError

PROCUREMENT_TABLES = frozenset({
    "suppliers", "purchase_orders", "purchase_order_items",
    "invoices", "invoice_items", "contracts",
})
SALES_TABLES = frozenset({
    "customers", "sales_orders", "sales_order_items",
    "sales_invoices", "sales_invoice_items",
})
SHARED_TABLES = frozenset({"products", "categories", "departments", "employees"})
ALLOWED_TABLES = PROCUREMENT_TABLES | SALES_TABLES | SHARED_TABLES

MAX_ROWS = 1000

# Statement / clause types that must never appear anywhere in a generated query.
_FORBIDDEN_NODES = tuple(
    t for t in (
        getattr(exp, name, None)
        for name in (
            "Insert", "Update", "Delete", "Merge", "Create", "Drop", "Alter",
            "AlterTable", "TruncateTable", "Command", "Into", "Copy", "Grant",
            "Set", "Use", "Transaction", "Commit", "Rollback", "Lock",
        )
    )
    if t is not None
)

_FORBIDDEN_FUNCTIONS = frozenset({
    "current_setting", "set_config",
    "query_to_xml", "query_to_xml_and_xmlschema", "query_to_xmlschema",
    "table_to_xml", "cursor_to_xml", "schema_to_xml", "database_to_xml",
})
_FORBIDDEN_FUNCTION_PREFIXES = ("pg_", "lo_", "dblink")


def _function_name(func: exp.Func) -> str:
    if isinstance(func, exp.Anonymous):
        return str(func.name).lower()
    return func.sql_name().lower()


def _parse_single_select(sql: str) -> exp.Expression:
    try:
        statements = [s for s in sqlglot.parse(sql, read="postgres") if s is not None]
    except ParseError as e:
        raise SQLValidationError(f"Generated SQL could not be parsed: {e}", sql=sql)

    if len(statements) != 1:
        raise SQLValidationError("Exactly one SQL statement is allowed", sql=sql)

    stmt = statements[0]
    if not isinstance(stmt, (exp.Select, exp.Union, exp.Except, exp.Intersect)):
        raise SQLValidationError("Only SELECT queries are allowed", sql=sql)
    return stmt


def extract_tables(sql: str) -> Set[str]:
    """Return the real (non-CTE) table names referenced by a query, lower-cased."""
    stmt = _parse_single_select(sql.strip().rstrip(";"))
    cte_names = {cte.alias_or_name.lower() for cte in stmt.find_all(exp.CTE)}
    return {
        t.name.lower()
        for t in stmt.find_all(exp.Table)
        if t.name and not (t.name.lower() in cte_names and not t.db)
    }


def validate_readonly_sql(sql: str) -> str:
    """
    Validate LLM-generated SQL. Returns the cleaned SQL (trailing semicolon removed).

    Raises:
        SQLValidationError: if the query is not a single, read-only SELECT over allowed tables.
    """
    if not sql or not isinstance(sql, str):
        raise SQLValidationError("SQL query is empty or invalid", sql=sql)

    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned:
        raise SQLValidationError("SQL query is empty", sql=sql)

    stmt = _parse_single_select(cleaned)

    for node in stmt.walk():
        if isinstance(node, _FORBIDDEN_NODES):
            raise SQLValidationError(
                f"Forbidden SQL operation: {type(node).__name__.upper()}", sql=cleaned
            )

    cte_names = {cte.alias_or_name.lower() for cte in stmt.find_all(exp.CTE)}
    for table in stmt.find_all(exp.Table):
        name = (table.name or "").lower()
        schema = (table.db or "").lower()
        if not name:
            continue  # table-valued function, e.g. generate_series(...); functions checked below
        if schema and schema != "public":
            raise SQLValidationError(f"Access to schema '{schema}' is not allowed", sql=cleaned)
        if name in cte_names and not schema:
            continue
        if name not in ALLOWED_TABLES:
            raise SQLValidationError(f"Access to table '{name}' is not allowed", sql=cleaned)

    for func in stmt.find_all(exp.Func):
        fname = _function_name(func)
        if fname in _FORBIDDEN_FUNCTIONS or fname.startswith(_FORBIDDEN_FUNCTION_PREFIXES):
            raise SQLValidationError(f"Function '{fname}' is not allowed", sql=cleaned)

    return cleaned


async def fetch_readonly(
    pool: asyncpg.Pool,
    sql: str,
    timeout_ms: int,
    max_rows: int = MAX_ROWS,
) -> List[Dict[str, Any]]:
    """
    Run an already-validated query in a READ ONLY transaction with a statement timeout.
    At most `max_rows` rows are fetched, without rewriting the query.
    """
    async with pool.acquire() as conn:
        async with conn.transaction(readonly=True):
            await conn.execute(f"SET LOCAL statement_timeout = {int(timeout_ms)}")
            cursor = await conn.cursor(sql)
            rows = await cursor.fetch(max_rows)
    return [dict(row) for row in rows]
