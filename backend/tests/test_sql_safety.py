import pytest

from app.core.exceptions import SQLValidationError
from app.services.sql_safety import extract_tables, validate_readonly_sql


ALLOWED = [
    "SELECT COALESCE(SUM(total_amount), 0) AS spend FROM purchase_orders WHERE status NOT IN ('Draft', 'Cancelled')",
    "SELECT s.company_name, SUM(po.total_amount) AS spend FROM suppliers s JOIN purchase_orders po ON po.supplier_id = s.supplier_id GROUP BY s.company_name ORDER BY spend DESC LIMIT 10;",
    "WITH monthly AS (SELECT TO_CHAR(order_date, 'YYYY-MM') AS m, SUM(total_amount) AS t FROM purchase_orders GROUP BY 1) SELECT * FROM monthly ORDER BY t DESC",
    "SELECT p1.product_name FROM products p1 JOIN products p2 ON p1.finished_good_id = p2.product_id",
    "SELECT * FROM public.customers LIMIT 5",
    "SELECT customer_id FROM sales_orders UNION SELECT customer_id FROM sales_invoices",
    "SELECT created_at, updated_at FROM purchase_orders WHERE notes ILIKE '%delete%'",
    "SELECT d.department_name FROM departments d, employees e WHERE e.department_id = d.department_id",
    "SELECT * FROM generate_series(1, 3) AS g(n)",
]

BLOCKED = [
    "DELETE FROM suppliers",
    "WITH d AS (DELETE FROM suppliers RETURNING *) SELECT * FROM d",
    "UPDATE suppliers SET rating = 0 WHERE supplier_id IN (SELECT supplier_id FROM suppliers)",
    "INSERT INTO suppliers SELECT * FROM suppliers",
    "SELECT 1 FROM suppliers; DROP TABLE suppliers",
    "SELECT * INTO backup_suppliers FROM suppliers",
    "SELECT session_id, user_id FROM sessions",
    "SELECT username, password_hash FROM users",
    "SELECT * FROM pg_catalog.pg_user",
    "SELECT table_name FROM information_schema.tables",
    "SELECT pg_read_file('/etc/passwd') FROM suppliers",
    "SELECT pg_sleep(30) FROM suppliers",
    "SELECT query_to_xml('select * from sessions', true, true, '') FROM suppliers",
    "SELECT current_setting('data_directory') FROM suppliers",
    "SELECT * FROM suppliers FOR UPDATE",
    "",
]


@pytest.mark.parametrize("sql", ALLOWED)
def test_allows_read_only_business_queries(sql):
    cleaned = validate_readonly_sql(sql)
    assert not cleaned.endswith(";")


@pytest.mark.parametrize("sql", BLOCKED)
def test_blocks_writes_and_sensitive_objects(sql):
    with pytest.raises(SQLValidationError):
        validate_readonly_sql(sql)


def test_extract_tables_ignores_cte_names():
    sql = "WITH x AS (SELECT * FROM invoices) SELECT * FROM x JOIN suppliers s ON s.supplier_id = x.supplier_id"
    assert extract_tables(sql) == {"invoices", "suppliers"}
