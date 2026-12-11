"""
Dashboard API endpoints for metrics display.
"""
from fastapi import APIRouter, HTTPException, Request, Query, Depends
from typing import Optional
from datetime import datetime
import json
import structlog
import asyncio
import asyncpg
from redis.asyncio import Redis

from app.services.metrics_calculator import MetricsCalculator
from app.core.config import get_settings
from app.api.middleware.permissions import require_permission
from app.core.exceptions import DatabaseConnectionError
from app.services.error_recovery import retry_with_backoff
from app.core.ids import normalize_user_id

logger = structlog.get_logger(__name__)


async def _data_access(request: Request, user: dict) -> tuple[bool, bool]:
    """Return (can_see_procurement, can_see_sales) for the current user."""
    rbac_service = getattr(request.app.state, "rbac_service", None)
    user_id = normalize_user_id(user.get("user_id")) if user else None
    if not (rbac_service and user_id):
        return False, False
    return (
        await rbac_service.check_data_access(user_id, "procurement"),
        await rbac_service.check_data_access(user_id, "sales"),
    )


def _filter_metrics_for_user(metrics: dict, can_procurement: bool, can_sales: bool) -> dict:
    """Zero out the metrics the user may not see. Never mutates the cached dict."""
    descriptions = metrics.get("calculation_description", {}) or {}
    visible = {
        "total_spend": can_procurement,
        "total_savings": can_procurement,
        "total_sales": can_sales,
    }
    filtered = dict(metrics)
    for key, allowed in visible.items():
        if not allowed:
            filtered[key] = 0
    filtered["calculation_description"] = {k: v for k, v in descriptions.items() if visible.get(k, True)}
    return filtered


router = APIRouter()


async def check_database_health(db_pool) -> bool:
    """
    Check if database connection pool is healthy.
    
    Args:
        db_pool: Database connection pool
        
    Returns:
        True if database is healthy, False otherwise
    """
    try:
        async with db_pool.acquire() as conn:
            await asyncio.wait_for(conn.execute("SELECT 1"), timeout=5.0)
            return True
    except Exception as e:
        logger.warning("database_health_check_failed", error=str(e))
        return False


async def validate_metrics_result(metrics: dict, db_pool, year: int) -> bool:
    """
    Validate that metrics result is legitimate (not an error).
    If all metrics are 0, verify that the year actually has no data.
    
    Args:
        metrics: Calculated metrics dictionary
        db_pool: Database connection pool
        year: Year being calculated
        
    Returns:
        True if metrics are valid, False if they appear to be errors
    """
    # If any metric is non-zero, it's valid
    total_spend = metrics.get("total_spend", 0)
    total_sales = metrics.get("total_sales", 0)
    total_savings = metrics.get("total_savings", 0)
    
    if total_spend > 0 or total_sales > 0 or total_savings > 0:
        logger.info("metrics_validation_passed", year=year, total_spend=total_spend, total_sales=total_sales, total_savings=total_savings)
        return True
    
    # If all are zero, check if year actually has data
    try:
        async with db_pool.acquire() as conn:
            # Check purchase orders
            po_count = await conn.fetchval("""
                SELECT COUNT(*) 
                FROM purchase_orders 
                WHERE EXTRACT(YEAR FROM order_date) = $1
            """, year) or 0
            
            # Check sales invoices
            sales_count = await conn.fetchval("""
                SELECT COUNT(*) 
                FROM sales_invoices 
                WHERE EXTRACT(YEAR FROM invoice_date) = $1
            """, year) or 0
            
            # Check invoices (fallback)
            inv_count = await conn.fetchval("""
                SELECT COUNT(*) 
                FROM invoices 
                WHERE EXTRACT(YEAR FROM invoice_date) = $1
            """, year) or 0
            
            total_count = po_count + sales_count + inv_count
            
            # If there's data but metrics are 0, it's likely an error
            if total_count > 0:
                logger.warning(
                    "metrics_validation_failed",
                    year=year,
                    purchase_orders_count=po_count,
                    sales_invoices_count=sales_count,
                    invoices_count=inv_count,
                    total_count=total_count,
                    message="Year has data but metrics are all zero - likely calculation error"
                )
                return False
            
            # No data = valid zero result
            logger.info("metrics_validation_passed_zero_data", year=year, message="Year has no data - zero metrics are valid")
            return True
    except Exception as e:
        logger.warning("metrics_validation_check_failed", error=str(e), year=year, exc_info=True)
        # If validation check fails, don't cache (safer to recalculate)
        return False


@retry_with_backoff(
    max_retries=2,
    initial_delay=0.5,
    max_delay=5.0,
    exponential_base=2.0,
    retryable_exceptions=(DatabaseConnectionError, asyncpg.PostgresConnectionError)
)
async def calculate_metrics_with_retry(metrics_calculator: MetricsCalculator, year: int) -> dict:
    """
    Calculate metrics with retry logic for transient failures.
    
    Args:
        metrics_calculator: Metrics calculator instance
        year: Year to calculate metrics for
        
    Returns:
        Calculated metrics dictionary
    """
    return await metrics_calculator.calculate_all_metrics_year(year)


@router.get("/metrics")
async def get_dashboard_metrics(
    request: Request,
    user: dict = Depends(require_permission("view_dashboard"))
):
    """
    Dashboard headline metrics for the configured dashboard year.

    The full (unfiltered) metrics are cached in Redis under one key; role filtering is
    applied per request after the cache read, so a cached entry can never leak data to
    a user without access, and one user's filtered view is never served to another.
    """
    db_pool = getattr(request.app.state, "db_pool", None)
    if not db_pool:
        raise HTTPException(status_code=503, detail="Database connection not available")

    can_procurement, can_sales = await _data_access(request, user)
    redis_client: Optional[Redis] = getattr(request.app.state, "redis", None)
    year = get_settings().dashboard_year
    cache_key = f"dashboard:metrics:{year}"

    metrics = None
    if redis_client:
        try:
            cached = await redis_client.get(cache_key)
            if cached:
                metrics = json.loads(cached)
                logger.info("dashboard_metrics_cache_hit", year=year)
        except Exception as e:
            logger.warning("dashboard_metrics_cache_read_error", error=str(e))

    if metrics is None:
        if not await check_database_health(db_pool):
            raise HTTPException(
                status_code=503,
                detail="Database is temporarily unavailable. Please try again in a moment."
            )
        try:
            metrics = await calculate_metrics_with_retry(MetricsCalculator(db_pool), year)
        except Exception as e:
            logger.error("dashboard_metrics_calculation_failed", error=str(e), year=year, exc_info=True)
            raise HTTPException(status_code=503, detail="Failed to calculate dashboard metrics")

        # Only cache results that look legitimate (all-zero with existing data = calc error)
        if redis_client and await validate_metrics_result(metrics, db_pool, metrics.get("year", year)):
            try:
                await redis_client.setex(cache_key, 365 * 24 * 60 * 60, json.dumps(metrics))
                logger.info("dashboard_metrics_cached_on_demand", year=year)
            except Exception as e:
                logger.warning("dashboard_metrics_cache_write_error", error=str(e))

    return _filter_metrics_for_user(metrics, can_procurement, can_sales)


@router.get("/spend-details")
async def get_spend_details(
    request: Request,
    year: Optional[int] = Query(None),
    user: dict = Depends(require_permission("view_dashboard"))
):
    """
    Get detailed procurement spend metrics.
    Only accessible to admin and procurement_manager roles.
    """
    # Check if user has access to procurement data
    rbac_service = getattr(request.app.state, 'rbac_service', None)
    user_id = normalize_user_id(user.get("user_id")) if user else None
    
    if rbac_service and user_id:
        is_admin = await rbac_service.is_admin(user_id)
        has_procurement_access = await rbac_service.check_data_access(user_id, "procurement")
        
        if not is_admin and not has_procurement_access:
            raise HTTPException(
                status_code=403,
                detail="Access denied: You do not have permission to view procurement data"
            )
    """
    Get detailed spending breakdown for a given year.
    Returns top products, suppliers, countries, departments, categories, and monthly trend (all 12 months).
    
    Args:
        year: Year (defaults to current year)
    
    Returns:
        Detailed spending breakdown with various aggregations
    """
    try:
        db_pool = getattr(request.app.state, 'db_pool', None)
        if not db_pool:
            raise HTTPException(status_code=503, detail="Database connection not available")
        
        # Use provided year or current year
        if year is None:
            year = datetime.now().year
        
        async with db_pool.acquire() as conn:
            # Top Products by Spend (for entire year) - only from purchase orders
            top_products = await conn.fetch("""
                SELECT 
                    p.product_name,
                    COALESCE(SUM(poi.line_total), 0) as total_spend
                FROM products p
                LEFT JOIN purchase_order_items poi ON p.product_id = poi.product_id
                LEFT JOIN purchase_orders po ON poi.po_id = po.po_id
                    AND EXTRACT(YEAR FROM po.order_date) = $1
                GROUP BY p.product_id, p.product_name
                HAVING COALESCE(SUM(poi.line_total), 0) > 0
                ORDER BY total_spend DESC
                LIMIT 10
            """, year)
            
            # Top Suppliers by Spend (for entire year) - only from purchase orders
            top_suppliers = await conn.fetch("""
                SELECT 
                    s.company_name as supplier_name,
                    s.country,
                    COALESCE(SUM(po.total_amount), 0) as total_spend
                FROM suppliers s
                LEFT JOIN purchase_orders po ON s.supplier_id = po.supplier_id
                    AND EXTRACT(YEAR FROM po.order_date) = $1
                GROUP BY s.supplier_id, s.company_name, s.country
                HAVING COALESCE(SUM(po.total_amount), 0) > 0
                ORDER BY total_spend DESC
                LIMIT 10
            """, year)
            
            # Spending by Country (for entire year) - only from purchase orders
            by_country = await conn.fetch("""
                SELECT 
                    COALESCE(s.country, 'Unknown') as country,
                    COALESCE(SUM(po.total_amount), 0) as total_spend
                FROM suppliers s
                LEFT JOIN purchase_orders po ON s.supplier_id = po.supplier_id
                    AND EXTRACT(YEAR FROM po.order_date) = $1
                GROUP BY s.country
                HAVING COALESCE(SUM(po.total_amount), 0) > 0
                ORDER BY total_spend DESC
            """, year)
            
            # Spending by Department (for entire year)
            by_department = await conn.fetch("""
                SELECT 
                    d.department_name,
                    COALESCE(SUM(po.total_amount), 0) as total_spend
                FROM departments d
                LEFT JOIN purchase_orders po ON d.department_id = po.department_id
                    AND EXTRACT(YEAR FROM po.order_date) = $1
                GROUP BY d.department_id, d.department_name
                HAVING COALESCE(SUM(po.total_amount), 0) > 0
                ORDER BY total_spend DESC
                LIMIT 10
            """, year)
            
            # Spending by Category (for entire year) - only from purchase orders
            by_category = await conn.fetch("""
                SELECT 
                    c.category_name,
                    COALESCE(SUM(poi.line_total), 0) as total_spend
                FROM categories c
                LEFT JOIN products p ON c.category_id = p.category_id
                LEFT JOIN purchase_order_items poi ON p.product_id = poi.product_id
                LEFT JOIN purchase_orders po ON poi.po_id = po.po_id
                    AND EXTRACT(YEAR FROM po.order_date) = $1
                GROUP BY c.category_id, c.category_name
                HAVING COALESCE(SUM(poi.line_total), 0) > 0
                ORDER BY total_spend DESC
                LIMIT 10
            """, year)
            
            # Monthly Trend (all 12 months of the year) - only from purchase orders
            year_str = str(year)
            monthly_trend = await conn.fetch("""
                SELECT 
                    TO_CHAR(month_date, 'YYYY-MM') as month,
                    COALESCE(SUM(po.total_amount), 0) as total_spend
                FROM generate_series(
                    TO_DATE($1 || '-01-01', 'YYYY-MM-DD'),
                    TO_DATE($1 || '-12-01', 'YYYY-MM-DD'),
                    '1 month'::interval
                ) as month_date
                LEFT JOIN purchase_orders po ON 
                    EXTRACT(YEAR FROM po.order_date) = $2
                    AND EXTRACT(MONTH FROM po.order_date) = EXTRACT(MONTH FROM month_date)
                GROUP BY month_date
                ORDER BY month_date
            """, year_str, year)
            
            # Calculate total spend for percentages - only from purchase orders
            total_spend = await conn.fetchval("""
                SELECT COALESCE(SUM(total_amount), 0)
                FROM purchase_orders
                WHERE EXTRACT(YEAR FROM order_date) = $1
            """, year) or 0.0
            total_spend = float(total_spend)
            
            # Format results
            def format_row(row):
                spend = float(row.get("total_spend", 0))
                return {
                    **dict(row),
                    "total_spend": spend,
                    "percentage": (spend / total_spend * 100) if total_spend > 0 else 0
                }
            
            return {
                "year": year,
                "total_spend": total_spend,
                "calculation_description": {
                    "formula": "Total Spend = SUM(purchase_orders.total_amount)",
                    "description": "Sum of all purchase order amounts",
                    "breakdown_by": ["products", "suppliers", "countries", "departments", "categories"],
                    "period": f"Year {year}"
                },
                "top_products": [format_row(row) for row in top_products],
                "top_suppliers": [format_row(row) for row in top_suppliers],
                "by_country": [format_row(row) for row in by_country],
                "by_department": [format_row(row) for row in by_department],
                "by_category": [format_row(row) for row in by_category],
                "monthly_trend": [{"month": row["month"], "total_spend": float(row["total_spend"])} for row in monthly_trend]
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error("get_spend_details_error", error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to retrieve spend details: {str(e)}")


@router.get("/sales-details")
async def get_sales_details(
    request: Request,
    year: Optional[int] = Query(None),
    user: dict = Depends(require_permission("view_dashboard"))
):
    """
    Get detailed sales metrics.
    Only accessible to admin and sales_manager roles.
    """
    # Check if user has access to sales data
    rbac_service = getattr(request.app.state, 'rbac_service', None)
    user_id = normalize_user_id(user.get("user_id")) if user else None
    
    if rbac_service and user_id:
        is_admin = await rbac_service.is_admin(user_id)
        has_sales_access = await rbac_service.check_data_access(user_id, "sales")
        
        if not is_admin and not has_sales_access:
            raise HTTPException(
                status_code=403,
                detail="Access denied: You do not have permission to view sales data"
            )
    """
    Get detailed sales breakdown for a given year.
    Returns top products, customers, countries, sales reps, categories, and monthly trend (all 12 months).
    
    Args:
        year: Year (defaults to current year)
    
    Returns:
        Detailed sales breakdown with various aggregations
    """
    try:
        db_pool = getattr(request.app.state, 'db_pool', None)
        if not db_pool:
            raise HTTPException(status_code=503, detail="Database connection not available")
        
        # Use provided year or current year
        if year is None:
            year = datetime.now().year
        
        async with db_pool.acquire() as conn:
            # Top Products by Sales (for entire year)
            top_products = await conn.fetch("""
                SELECT 
                    p.product_name,
                    COALESCE(SUM(sii.line_total), 0) + COALESCE(SUM(soi.line_total), 0) as total_sales
                FROM products p
                LEFT JOIN sales_invoice_items sii ON p.product_id = sii.product_id
                LEFT JOIN sales_invoices si ON sii.sales_invoice_id = si.sales_invoice_id
                    AND EXTRACT(YEAR FROM si.invoice_date) = $1
                LEFT JOIN sales_order_items soi ON p.product_id = soi.product_id
                LEFT JOIN sales_orders so ON soi.so_id = so.so_id
                    AND EXTRACT(YEAR FROM so.order_date) = $1
                GROUP BY p.product_id, p.product_name
                HAVING (COALESCE(SUM(sii.line_total), 0) + COALESCE(SUM(soi.line_total), 0)) > 0
                ORDER BY total_sales DESC
                LIMIT 10
            """, year)
            
            # Top Customers by Sales (for entire year)
            top_customers = await conn.fetch("""
                SELECT 
                    c.company_name as customer_name,
                    c.country,
                    COALESCE(SUM(si.total_amount), 0) as total_sales
                FROM customers c
                LEFT JOIN sales_invoices si ON c.customer_id = si.customer_id
                    AND EXTRACT(YEAR FROM si.invoice_date) = $1
                GROUP BY c.customer_id, c.company_name, c.country
                HAVING COALESCE(SUM(si.total_amount), 0) > 0
                ORDER BY total_sales DESC
                LIMIT 10
            """, year)
            
            # Sales by Country (for entire year)
            by_country = await conn.fetch("""
                SELECT 
                    COALESCE(c.country, 'Unknown') as country,
                    COALESCE(SUM(si.total_amount), 0) as total_sales
                FROM customers c
                LEFT JOIN sales_invoices si ON c.customer_id = si.customer_id
                    AND EXTRACT(YEAR FROM si.invoice_date) = $1
                GROUP BY c.country
                HAVING COALESCE(SUM(si.total_amount), 0) > 0
                ORDER BY total_sales DESC
            """, year)
            
            # Sales by Sales Rep (for entire year)
            by_sales_rep = await conn.fetch("""
                SELECT 
                    e.first_name || ' ' || e.last_name as sales_rep_name,
                    COALESCE(SUM(si.total_amount), 0) as total_sales
                FROM employees e
                LEFT JOIN sales_orders so ON e.employee_id = so.sales_rep_id
                LEFT JOIN sales_invoices si ON so.so_id = si.so_id
                    AND EXTRACT(YEAR FROM si.invoice_date) = $1
                GROUP BY e.employee_id, e.first_name, e.last_name
                HAVING COALESCE(SUM(si.total_amount), 0) > 0
                ORDER BY total_sales DESC
                LIMIT 10
            """, year)
            
            # Sales by Category (for entire year)
            by_category = await conn.fetch("""
                SELECT 
                    c.category_name,
                    COALESCE(SUM(sii.line_total), 0) + COALESCE(SUM(soi.line_total), 0) as total_sales
                FROM categories c
                LEFT JOIN products p ON c.category_id = p.category_id
                LEFT JOIN sales_invoice_items sii ON p.product_id = sii.product_id
                LEFT JOIN sales_invoices si ON sii.sales_invoice_id = si.sales_invoice_id
                    AND EXTRACT(YEAR FROM si.invoice_date) = $1
                LEFT JOIN sales_order_items soi ON p.product_id = soi.product_id
                LEFT JOIN sales_orders so ON soi.so_id = so.so_id
                    AND EXTRACT(YEAR FROM so.order_date) = $1
                GROUP BY c.category_id, c.category_name
                HAVING (COALESCE(SUM(sii.line_total), 0) + COALESCE(SUM(soi.line_total), 0)) > 0
                ORDER BY total_sales DESC
                LIMIT 10
            """, year)
            
            # Monthly Sales Trend (all 12 months of the year)
            year_str = str(year)
            monthly_trend = await conn.fetch("""
                SELECT 
                    TO_CHAR(month_date, 'YYYY-MM') as month,
                    COALESCE(SUM(si.total_amount), 0) as total_sales
                FROM generate_series(
                    TO_DATE($1 || '-01-01', 'YYYY-MM-DD'),
                    TO_DATE($1 || '-12-01', 'YYYY-MM-DD'),
                    '1 month'::interval
                ) as month_date
                LEFT JOIN sales_invoices si ON date_trunc('month', si.invoice_date) = month_date
                    AND EXTRACT(YEAR FROM si.invoice_date) = $2
                GROUP BY month_date
                ORDER BY month_date
            """, year_str, year)
            
            # Calculate total sales for percentages
            total_sales_raw = await conn.fetchval("""
                SELECT COALESCE(SUM(total_amount), 0)
                FROM sales_invoices
                WHERE EXTRACT(YEAR FROM invoice_date) = $1
            """, year) or 0.0
            total_sales = float(total_sales_raw)
            
            # Format results
            def format_row(row):
                sales = float(row.get("total_sales", 0))
                return {
                    **dict(row),
                    "total_sales": sales,
                    "percentage": (sales / total_sales * 100) if total_sales > 0 else 0
                }
            
            return {
                "year": year,
                "total_sales": total_sales,
                "calculation_description": {
                    "formula": "Total Sales = SUM(sales_invoices.total_amount)",
                    "description": "Sum of all sales invoice amounts",
                    "breakdown_by": ["products", "customers", "countries", "sales_reps", "categories"],
                    "period": f"Year {year}"
                },
                "top_products": [format_row(row) for row in top_products],
                "top_customers": [format_row(row) for row in top_customers],
                "by_country": [format_row(row) for row in by_country],
                "by_sales_rep": [format_row(row) for row in by_sales_rep],
                "by_category": [format_row(row) for row in by_category],
                "monthly_trend": [{"month": row["month"], "total_sales": float(row["total_sales"])} for row in monthly_trend]
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error("get_sales_details_error", error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to retrieve sales details: {str(e)}")


@router.get("/savings-details")
async def get_savings_details(
    request: Request,
    year: Optional[int] = Query(None),
    user: dict = Depends(require_permission("view_dashboard"))
):
    """
    Get detailed savings breakdown for a given year.
    Returns top products, suppliers, countries, departments, categories, and monthly trend (all 12 months).
    Optimized with single SQL query instead of loops, and Redis caching.
    
    Args:
        year: Year (defaults to current year)
    
    Returns:
        Detailed savings breakdown with various aggregations
    """
    try:
        db_pool = getattr(request.app.state, 'db_pool', None)
        if not db_pool:
            raise HTTPException(status_code=503, detail="Database connection not available")
        
        # Savings are derived from procurement data (previously unchecked)
        can_procurement, _ = await _data_access(request, user)
        if not can_procurement:
            raise HTTPException(
                status_code=403,
                detail="Access denied: You do not have permission to view procurement savings."
            )

        # Use provided year or current year
        if year is None:
            year = datetime.now().year

        redis_client: Optional[Redis] = getattr(request.app.state, "redis", None)

        # Try to get from cache first
        cache_key = f"dashboard:savings-details:{year}"
        if redis_client:
            try:
                cached_data = await redis_client.get(cache_key)
                if cached_data:
                    logger.info("savings_details_cache_hit", year=year)
                    return json.loads(cached_data)
            except Exception as e:
                logger.warning("savings_details_cache_read_error", error=str(e))
        
        last_year = year - 1
        
        metrics_calc = MetricsCalculator(db_pool)
        
        # Calculate total savings for the year
        total_savings = await metrics_calc.calculate_total_savings_year(year)
        
        async with db_pool.acquire() as conn:
            # Optimized: Get current year product data in one query
            current_year_products = await conn.fetch("""
                SELECT 
                    product_id,
                    EXTRACT(MONTH FROM date_val)::int as month_num,
                    AVG(unit_price) as current_avg_price,
                    SUM(quantity) as current_volume
                FROM (
                    SELECT 
                        ii.product_id,
                        ii.unit_price,
                        ii.quantity,
                        i.invoice_date as date_val
                    FROM invoice_items ii
                    JOIN invoices i ON ii.invoice_id = i.invoice_id
                    WHERE EXTRACT(YEAR FROM i.invoice_date) = $1
                    
                    UNION ALL
                    
                    SELECT 
                        poi.product_id,
                        poi.unit_price,
                        poi.quantity,
                        po.order_date as date_val
                    FROM purchase_order_items poi
                    JOIN purchase_orders po ON poi.po_id = po.po_id
                    WHERE EXTRACT(YEAR FROM po.order_date) = $1
                ) combined
                GROUP BY product_id, EXTRACT(MONTH FROM date_val)
                HAVING SUM(quantity) > 0
            """, year)
            
            # Get last year's prices in one query
            last_year_prices = await conn.fetch("""
                SELECT 
                    product_id,
                    EXTRACT(MONTH FROM date_val)::int as month_num,
                    AVG(unit_price) as last_year_avg_price
                FROM (
                    SELECT 
                        ii.product_id,
                        ii.unit_price,
                        i.invoice_date as date_val
                    FROM invoice_items ii
                    JOIN invoices i ON ii.invoice_id = i.invoice_id
                    WHERE EXTRACT(YEAR FROM i.invoice_date) = $1
                    
                    UNION ALL
                    
                    SELECT 
                        poi.product_id,
                        poi.unit_price,
                        po.order_date as date_val
                    FROM purchase_order_items poi
                    JOIN purchase_orders po ON poi.po_id = po.po_id
                    WHERE EXTRACT(YEAR FROM po.order_date) = $1
                ) combined
                GROUP BY product_id, EXTRACT(MONTH FROM date_val)
            """, last_year)
            
            # Build lookup maps
            last_year_price_map = {(row['product_id'], row['month_num']): float(row['last_year_avg_price'] or 0) 
                                   for row in last_year_prices}
            
            # Get product names
            product_ids_set = {row['product_id'] for row in current_year_products}
            if product_ids_set:
                product_names = await conn.fetch("""
                    SELECT product_id, product_name
                    FROM products
                    WHERE product_id = ANY($1::uuid[])
                """, list(product_ids_set))
                product_name_map = {row['product_id']: row['product_name'] for row in product_names}
            else:
                product_name_map = {}
            
            # Calculate product savings in Python (fast for small datasets)
            product_savings_map = {}
            for row in current_year_products:
                product_id = row['product_id']
                month_num = row['month_num']
                current_price = float(row['current_avg_price'] or 0)
                current_volume = float(row['current_volume'] or 0)
                
                if current_volume == 0:
                    continue
                
                key = (product_id, month_num)
                last_year_price = last_year_price_map.get(key)
                
                if last_year_price is None or last_year_price == 0:
                    continue
                
                price_difference = current_price - last_year_price
                product_savings = price_difference * current_volume
                
                if product_savings > 0:
                    if product_id not in product_savings_map:
                        product_savings_map[product_id] = {
                            "product_name": product_name_map.get(product_id, "Unknown"),
                            "total_savings": 0.0
                        }
                    product_savings_map[product_id]["total_savings"] += product_savings
            
            # Convert to list and sort
            product_savings_data = sorted(
                [{"product_id": pid, "product_name": data["product_name"], "total_savings": data["total_savings"]}
                 for pid, data in product_savings_map.items()],
                key=lambda x: x['total_savings'],
                reverse=True
            )[:100]
            
            # Format top products
            top_products = [
                {
                    "product_name": row["product_name"],
                    "total_savings": float(row["total_savings"]),
                    "percentage": (float(row["total_savings"]) / total_savings * 100) if total_savings > 0 else 0
                }
                for row in product_savings_data[:10]
            ]
            
            # Optimized: Single query for aggregations by supplier, country, department, category
            if product_savings_data:
                product_ids = [row["product_id"] for row in product_savings_data]
                product_savings_map = {row["product_id"]: float(row["total_savings"]) for row in product_savings_data}
                
                # Get all aggregations in parallel with optimized queries
                # By Category
                category_savings = await conn.fetch("""
                    SELECT 
                        COALESCE(c.category_name, 'Uncategorized') as category_name,
                        SUM(ps.total_savings) as total_savings
                    FROM (
                        SELECT UNNEST($1::uuid[]) as product_id,
                               UNNEST($2::numeric[]) as total_savings
                    ) ps
                    JOIN products p ON ps.product_id = p.product_id
                    LEFT JOIN categories c ON p.category_id = c.category_id
                    GROUP BY c.category_name
                    ORDER BY total_savings DESC
                    LIMIT 10
                """, product_ids, list(product_savings_map.values()))
                
                by_category_list = [
                    {
                        "category_name": row["category_name"],
                        "total_savings": float(row["total_savings"]),
                        "percentage": (float(row["total_savings"]) / total_savings * 100) if total_savings > 0 else 0
                    }
                    for row in category_savings
                ]
                
                # By Supplier and Country (combined query)
                supplier_savings = await conn.fetch("""
                    WITH product_supplier_map AS (
                        SELECT DISTINCT
                            ps.product_id,
                            s.supplier_id,
                            s.company_name,
                            COALESCE(s.country, 'Unknown') as country,
                            ps.total_savings / COUNT(*) OVER (PARTITION BY ps.product_id) as savings_per_supplier
                        FROM (
                            SELECT UNNEST($1::uuid[]) as product_id,
                                   UNNEST($2::numeric[]) as total_savings
                        ) ps
                        JOIN purchase_order_items poi ON ps.product_id = poi.product_id
                        JOIN purchase_orders po ON poi.po_id = po.po_id
                        JOIN suppliers s ON po.supplier_id = s.supplier_id
                        WHERE EXTRACT(YEAR FROM po.order_date) = $3
                        
                        UNION
                        
                        SELECT DISTINCT
                            ps.product_id,
                            s.supplier_id,
                            s.company_name,
                            COALESCE(s.country, 'Unknown') as country,
                            ps.total_savings / COUNT(*) OVER (PARTITION BY ps.product_id) as savings_per_supplier
                        FROM (
                            SELECT UNNEST($1::uuid[]) as product_id,
                                   UNNEST($2::numeric[]) as total_savings
                        ) ps
                        JOIN invoice_items ii ON ps.product_id = ii.product_id
                        JOIN invoices i ON ii.invoice_id = i.invoice_id
                        JOIN suppliers s ON i.supplier_id = s.supplier_id
                        WHERE EXTRACT(YEAR FROM i.invoice_date) = $3
                    )
                    SELECT 
                        supplier_id,
                        company_name as supplier_name,
                        country,
                        SUM(savings_per_supplier) as total_savings
                    FROM product_supplier_map
                    GROUP BY supplier_id, company_name, country
                    ORDER BY total_savings DESC
                    LIMIT 10
                """, product_ids, list(product_savings_map.values()), year)
                
                top_suppliers = [
                    {
                        "supplier_name": row["supplier_name"],
                        "country": row["country"],
                        "total_savings": float(row["total_savings"]),
                        "percentage": (float(row["total_savings"]) / total_savings * 100) if total_savings > 0 else 0
                    }
                    for row in supplier_savings
                ]
                
                # By Country (aggregate from supplier data)
                country_savings = await conn.fetch("""
                    WITH product_supplier_map AS (
                        SELECT DISTINCT
                            ps.product_id,
                            COALESCE(s.country, 'Unknown') as country,
                            ps.total_savings / COUNT(*) OVER (PARTITION BY ps.product_id) as savings_per_country
                        FROM (
                            SELECT UNNEST($1::uuid[]) as product_id,
                                   UNNEST($2::numeric[]) as total_savings
                        ) ps
                        JOIN purchase_order_items poi ON ps.product_id = poi.product_id
                        JOIN purchase_orders po ON poi.po_id = po.po_id
                        JOIN suppliers s ON po.supplier_id = s.supplier_id
                        WHERE EXTRACT(YEAR FROM po.order_date) = $3
                        
                        UNION
                        
                        SELECT DISTINCT
                            ps.product_id,
                            COALESCE(s.country, 'Unknown') as country,
                            ps.total_savings / COUNT(*) OVER (PARTITION BY ps.product_id) as savings_per_country
                        FROM (
                            SELECT UNNEST($1::uuid[]) as product_id,
                                   UNNEST($2::numeric[]) as total_savings
                        ) ps
                        JOIN invoice_items ii ON ps.product_id = ii.product_id
                        JOIN invoices i ON ii.invoice_id = i.invoice_id
                        JOIN suppliers s ON i.supplier_id = s.supplier_id
                        WHERE EXTRACT(YEAR FROM i.invoice_date) = $3
                    )
                    SELECT 
                        country,
                        SUM(savings_per_country) as total_savings
                    FROM product_supplier_map
                    GROUP BY country
                    ORDER BY total_savings DESC
                """, product_ids, list(product_savings_map.values()), year)
                
                by_country_list = [
                    {
                        "country": row["country"],
                        "total_savings": float(row["total_savings"]),
                        "percentage": (float(row["total_savings"]) / total_savings * 100) if total_savings > 0 else 0
                    }
                    for row in country_savings
                ]
                
                # By Department
                dept_savings = await conn.fetch("""
                    WITH product_dept_map AS (
                        SELECT DISTINCT
                            ps.product_id,
                            d.department_id,
                            d.department_name,
                            ps.total_savings / COUNT(*) OVER (PARTITION BY ps.product_id) as savings_per_dept
                        FROM (
                            SELECT UNNEST($1::uuid[]) as product_id,
                                   UNNEST($2::numeric[]) as total_savings
                        ) ps
                        JOIN purchase_order_items poi ON ps.product_id = poi.product_id
                        JOIN purchase_orders po ON poi.po_id = po.po_id
                        JOIN departments d ON po.department_id = d.department_id
                        WHERE EXTRACT(YEAR FROM po.order_date) = $3
                    )
                    SELECT 
                        department_name,
                        SUM(savings_per_dept) as total_savings
                    FROM product_dept_map
                    GROUP BY department_name
                    ORDER BY total_savings DESC
                    LIMIT 10
                """, product_ids, list(product_savings_map.values()), year)
                
                by_department_list = [
                    {
                        "department_name": row["department_name"],
                        "total_savings": float(row["total_savings"]),
                        "percentage": (float(row["total_savings"]) / total_savings * 100) if total_savings > 0 else 0
                    }
                    for row in dept_savings
                ]
            else:
                top_suppliers = []
                by_country_list = []
                by_department_list = []
                by_category_list = []
            
            # Monthly Savings Trend (all 12 months of the year) - use optimized batch calculation
            monthly_trend = []
            for month_num in range(1, 13):
                month_savings = await metrics_calc.calculate_total_savings(year, month_num)
                monthly_trend.append({
                    "month": f"{year}-{month_num:02d}",
                    "total_savings": month_savings
                })
            
            result = {
                "year": year,
                "total_savings": float(total_savings),
                "calculation_description": {
                    "formula": "Total Savings = Σ((current_year_price - last_year_price) × current_year_volume) for each product and month",
                    "description": "For each product in each month, compare current year's average price with previous year's same month price. Multiply price difference by current volume. Sum only positive values (negative = cost increase, not savings).",
                    "breakdown_by": ["products", "suppliers", "countries", "departments", "categories"],
                    "period": f"Year {year} (compared to {year-1})",
                    "note": "Only positive savings are counted. Price increases are excluded."
                },
                "top_products": top_products,
                "top_suppliers": top_suppliers,
                "by_country": by_country_list,
                "by_department": by_department_list,
                "by_category": by_category_list,
                "monthly_trend": monthly_trend
            }
            
            # Cache the result if Redis is available
            if redis_client:
                try:
                    ttl_seconds = 3600  # Cache for 1 hour (savings data changes less frequently)
                    await redis_client.setex(
                        cache_key,
                        ttl_seconds,
                        json.dumps(result)
                    )
                    logger.info("savings_details_cached", year=year)
                except Exception as e:
                    logger.warning("savings_details_cache_write_error", error=str(e))
            
            return result
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error("get_savings_details_error", error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to retrieve savings details: {str(e)}")

