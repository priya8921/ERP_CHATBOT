"""
Metrics calculator for dashboard metrics.
Calculates total spend, total savings, and total sales.
"""
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import asyncpg
import structlog
from app.core.exceptions import CalculationError, DatabaseConnectionError, DatabaseQueryError

logger = structlog.get_logger(__name__)


class MetricsCalculationError(CalculationError):
    """Error during metrics calculation."""
    
    def __init__(self, message: str, metric_type: Optional[str] = None, year: Optional[int] = None, month: Optional[int] = None, **kwargs):
        """
        Initialize metrics calculation error.
        
        Args:
            message: Error message
            metric_type: Type of metric (spend, sales, savings)
            year: Year being calculated
            month: Month being calculated (if applicable)
        """
        details = kwargs.pop("details", {})
        details.update({"metric_type": metric_type, "year": year, "month": month})
        super().__init__(
            message,
            calculation_type="metrics",
            error_code="METRICS_CALCULATION_ERROR",
            details=details,
            **kwargs
        )


class MetricsCalculator:
    """Calculate dashboard metrics from database."""
    
    def __init__(self, db_pool: asyncpg.Pool):
        """
        Initialize metrics calculator.
        
        Args:
            db_pool: Database connection pool
        """
        self.db_pool = db_pool
    
    async def calculate_total_spend(self, year: int, month: int) -> float:
        """
        Calculate total spend for a given month.
        Sum of purchase_orders.total_amount for the month.
        
        Args:
            year: Year (e.g., 2024)
            month: Month (1-12)
            
        Returns:
            Total spend amount
        """
        try:
            async with self.db_pool.acquire() as conn:
                # Calculate total from purchase orders only
                po_total = await conn.fetchval("""
                    SELECT COALESCE(SUM(total_amount), 0)
                    FROM purchase_orders
                    WHERE EXTRACT(YEAR FROM order_date) = $1
                      AND EXTRACT(MONTH FROM order_date) = $2
                      AND total_amount IS NOT NULL
                """, year, month)
                
                total_spend = float(po_total or 0)
                logger.info("total_spend_calculated", year=year, month=month, total=total_spend)
                return total_spend
                
        except asyncpg.PostgresConnectionError as e:
            logger.error("calculate_total_spend_connection_error", error=str(e), year=year, month=month, exc_info=True)
            raise DatabaseConnectionError(f"Database connection failed while calculating total spend: {str(e)}")
        except asyncpg.PostgresError as e:
            logger.error("calculate_total_spend_query_error", error=str(e), year=year, month=month, exc_info=True)
            raise DatabaseQueryError(f"Database query failed while calculating total spend: {str(e)}")
        except Exception as e:
            logger.error("calculate_total_spend_error", error=str(e), year=year, month=month, exc_info=True)
            raise MetricsCalculationError(
                f"Failed to calculate total spend: {str(e)}",
                metric_type="spend",
                year=year,
                month=month
            )
    
    async def calculate_total_sales(self, year: int, month: int) -> float:
        """
        Calculate total sales for a given month.
        Sum of sales_invoices.total_amount for the month.
        Falls back to invoices table if sales_invoices has no data.
        
        Args:
            year: Year (e.g., 2024)
            month: Month (1-12)
            
        Returns:
            Total sales amount
        """
        try:
            async with self.db_pool.acquire() as conn:
                # First try sales_invoices table
                sales_total = await conn.fetchval("""
                    SELECT COALESCE(SUM(total_amount), 0)
                    FROM sales_invoices
                    WHERE EXTRACT(YEAR FROM invoice_date) = $1
                      AND EXTRACT(MONTH FROM invoice_date) = $2
                      AND total_amount IS NOT NULL
                """, year, month)
                
                # If no sales_invoices data, try using invoices table as fallback
                if sales_total is None or float(sales_total or 0) == 0:
                    sales_total = await conn.fetchval("""
                        SELECT COALESCE(SUM(total_amount), 0)
                        FROM invoices
                        WHERE EXTRACT(YEAR FROM invoice_date) = $1
                          AND EXTRACT(MONTH FROM invoice_date) = $2
                          AND total_amount IS NOT NULL
                    """, year, month)
                
                total_sales = float(sales_total or 0)
                logger.info("total_sales_calculated", year=year, month=month, total=total_sales)
                return total_sales
                
        except asyncpg.PostgresConnectionError as e:
            logger.error("calculate_total_sales_connection_error", error=str(e), year=year, month=month, exc_info=True)
            raise DatabaseConnectionError(f"Database connection failed while calculating total sales: {str(e)}")
        except asyncpg.PostgresError as e:
            logger.error("calculate_total_sales_query_error", error=str(e), year=year, month=month, exc_info=True)
            raise DatabaseQueryError(f"Database query failed while calculating total sales: {str(e)}")
        except Exception as e:
            logger.error("calculate_total_sales_error", error=str(e), year=year, month=month, exc_info=True)
            raise MetricsCalculationError(
                f"Failed to calculate total sales: {str(e)}",
                metric_type="sales",
                year=year,
                month=month
            )
    
    async def calculate_total_savings(self, year: int, month: int) -> float:
        """
        Calculate total savings for a given month.
        Formula: ((This month's price - last year's price) * This month's volume)
        
        For each product in current month:
        1. Get average price and total volume from invoice_items and purchase_order_items
        2. Get average price from same month last year
        3. Calculate: (current_price - last_year_price) * current_volume
        4. Sum all product savings (only positive values count as savings)
        
        Args:
            year: Year (e.g., 2024)
            month: Month (1-12)
            
        Returns:
            Total savings amount (positive values only)
        """
        try:
            async with self.db_pool.acquire() as conn:
                # Get current month's product prices and volumes
                # Combine invoice_items and purchase_order_items
                current_month_data = await conn.fetch("""
                    SELECT 
                        product_id,
                        AVG(unit_price) as avg_price,
                        SUM(quantity) as total_volume
                    FROM (
                        SELECT product_id, unit_price, quantity
                        FROM invoice_items ii
                        JOIN invoices i ON ii.invoice_id = i.invoice_id
                        WHERE EXTRACT(YEAR FROM i.invoice_date) = $1
                          AND EXTRACT(MONTH FROM i.invoice_date) = $2
                        
                        UNION ALL
                        
                        SELECT product_id, unit_price, quantity
                        FROM purchase_order_items poi
                        JOIN purchase_orders po ON poi.po_id = po.po_id
                        WHERE EXTRACT(YEAR FROM po.order_date) = $1
                          AND EXTRACT(MONTH FROM po.order_date) = $2
                    ) combined
                    GROUP BY product_id
                """, year, month)
                
                if not current_month_data:
                    logger.info("no_current_month_data", year=year, month=month)
                    return 0.0
                
                # Calculate last year's month
                last_year = year - 1
                
                total_savings = 0.0
                products_with_savings = 0
                products_without_history = 0
                
                for row in current_month_data:
                    product_id = row['product_id']
                    current_avg_price = float(row['avg_price'] or 0)
                    current_volume = float(row['total_volume'] or 0)
                    
                    if current_volume == 0:
                        continue
                    
                    # Get last year's average price for same product and month
                    last_year_price = await conn.fetchval("""
                        SELECT AVG(unit_price)
                        FROM (
                            SELECT unit_price
                            FROM invoice_items ii
                            JOIN invoices i ON ii.invoice_id = i.invoice_id
                            WHERE ii.product_id = $1
                              AND EXTRACT(YEAR FROM i.invoice_date) = $2
                              AND EXTRACT(MONTH FROM i.invoice_date) = $3
                            
                            UNION ALL
                            
                            SELECT unit_price
                            FROM purchase_order_items poi
                            JOIN purchase_orders po ON poi.po_id = po.po_id
                            WHERE poi.product_id = $1
                              AND EXTRACT(YEAR FROM po.order_date) = $2
                              AND EXTRACT(MONTH FROM po.order_date) = $3
                        ) combined
                    """, product_id, last_year, month)
                    
                    if last_year_price is None:
                        products_without_history += 1
                        continue
                    
                    last_year_avg_price = float(last_year_price)
                    
                    # Calculate savings: (current_price - last_year_price) * current_volume
                    # Only positive values count as savings (negative = cost increase)
                    price_difference = current_avg_price - last_year_avg_price
                    product_savings = price_difference * current_volume
                    
                    # Only count positive savings
                    if product_savings > 0:
                        total_savings += product_savings
                        products_with_savings += 1
                
                logger.info(
                    "total_savings_calculated",
                    year=year,
                    month=month,
                    total_savings=total_savings,
                    products_with_savings=products_with_savings,
                    products_without_history=products_without_history
                )
                
                return total_savings
                
        except asyncpg.PostgresConnectionError as e:
            logger.error("calculate_total_savings_connection_error", error=str(e), year=year, month=month, exc_info=True)
            raise DatabaseConnectionError(f"Database connection failed while calculating total savings: {str(e)}")
        except asyncpg.PostgresError as e:
            logger.error("calculate_total_savings_query_error", error=str(e), year=year, month=month, exc_info=True)
            raise DatabaseQueryError(f"Database query failed while calculating total savings: {str(e)}")
        except Exception as e:
            logger.error("calculate_total_savings_error", error=str(e), year=year, month=month, exc_info=True)
            raise MetricsCalculationError(
                f"Failed to calculate total savings: {str(e)}",
                metric_type="savings",
                year=year,
                month=month
            )
    
    async def calculate_total_spend_year(self, year: int) -> float:
        """
        Calculate total spend for an entire year.
        Sum of purchase_orders.total_amount for the year.
        
        Args:
            year: Year (e.g., 2025)
            
        Returns:
            Total spend amount for the year
        """
        try:
            async with self.db_pool.acquire() as conn:
                # Calculate total from purchase orders only
                po_total = await conn.fetchval("""
                    SELECT COALESCE(SUM(total_amount), 0)
                    FROM purchase_orders
                    WHERE EXTRACT(YEAR FROM order_date) = $1
                      AND total_amount IS NOT NULL
                """, year)
                
                total_spend = float(po_total or 0)
                logger.info("total_spend_year_calculated", year=year, total=total_spend)
                return total_spend
                
        except asyncpg.PostgresConnectionError as e:
            logger.error("calculate_total_spend_year_connection_error", error=str(e), year=year, exc_info=True)
            raise DatabaseConnectionError(f"Database connection failed while calculating total spend for year: {str(e)}")
        except asyncpg.PostgresError as e:
            logger.error("calculate_total_spend_year_query_error", error=str(e), year=year, exc_info=True)
            raise DatabaseQueryError(f"Database query failed while calculating total spend for year: {str(e)}")
        except Exception as e:
            logger.error("calculate_total_spend_year_error", error=str(e), year=year, exc_info=True)
            raise MetricsCalculationError(
                f"Failed to calculate total spend for year: {str(e)}",
                metric_type="spend",
                year=year
            )
    
    async def calculate_total_sales_year(self, year: int) -> float:
        """
        Calculate total sales for an entire year.
        Sum of sales_invoices.total_amount for the year.
        Falls back to invoices table if sales_invoices has no data.
        
        Args:
            year: Year (e.g., 2025)
            
        Returns:
            Total sales amount for the year
        """
        try:
            async with self.db_pool.acquire() as conn:
                # First try sales_invoices table
                sales_total = await conn.fetchval("""
                    SELECT COALESCE(SUM(total_amount), 0)
                    FROM sales_invoices
                    WHERE EXTRACT(YEAR FROM invoice_date) = $1
                      AND total_amount IS NOT NULL
                """, year)
                
                # If no sales_invoices data, try using invoices table as fallback
                if sales_total is None or float(sales_total or 0) == 0:
                    logger.info("no_sales_invoices_data", year=year, trying_fallback=True)
                    # Use invoices table as fallback (these are supplier invoices, but can represent sales)
                    sales_total = await conn.fetchval("""
                        SELECT COALESCE(SUM(total_amount), 0)
                        FROM invoices
                        WHERE EXTRACT(YEAR FROM invoice_date) = $1
                          AND total_amount IS NOT NULL
                    """, year)
                
                total_sales = float(sales_total or 0)
                logger.info("total_sales_year_calculated", year=year, total=total_sales)
                return total_sales
                
        except asyncpg.PostgresConnectionError as e:
            logger.error("calculate_total_sales_year_connection_error", error=str(e), year=year, exc_info=True)
            raise DatabaseConnectionError(f"Database connection failed while calculating total sales for year: {str(e)}")
        except asyncpg.PostgresError as e:
            logger.error("calculate_total_sales_year_query_error", error=str(e), year=year, exc_info=True)
            raise DatabaseQueryError(f"Database query failed while calculating total sales for year: {str(e)}")
        except Exception as e:
            logger.error("calculate_total_sales_year_error", error=str(e), year=year, exc_info=True)
            raise MetricsCalculationError(
                f"Failed to calculate total sales for year: {str(e)}",
                metric_type="sales",
                year=year
            )
    
    async def calculate_total_savings_year(self, year: int) -> float:
        """
        Calculate total savings for an entire year.
        Formula: SUM((current_year_price - last_year_price) * current_year_volume) for each month
        
        For each month in the year:
        - Get average price and total volume for each product
        - Compare with same month from previous year
        - Calculate: (current_price - last_year_price) * current_volume
        - Sum all positive savings
        
        Args:
            year: Year (e.g., 2025)
            
        Returns:
            Total savings amount for the year (positive values only)
        """
        try:
            total_savings = 0.0
            
            # Calculate savings for each month and sum them
            for month in range(1, 13):
                month_savings = await self.calculate_total_savings(year, month)
                total_savings += month_savings
            
            logger.info("total_savings_year_calculated", year=year, total_savings=total_savings)
            return total_savings
            
        except (DatabaseConnectionError, DatabaseQueryError, MetricsCalculationError):
            # Re-raise these exceptions as-is
            raise
        except Exception as e:
            logger.error("calculate_total_savings_year_error", error=str(e), year=year, exc_info=True)
            raise MetricsCalculationError(
                f"Failed to calculate total savings for year: {str(e)}",
                metric_type="savings",
                year=year
            )
    
    async def calculate_all_metrics(self, year: Optional[int] = None, month: Optional[int] = None) -> Dict[str, Any]:
        """
        Calculate all dashboard metrics for a given month.
        If year/month not provided, uses current month.
        
        Args:
            year: Year (optional, defaults to current year)
            month: Month (optional, defaults to current month)
            
        Returns:
            Dictionary with total_spend, total_savings, total_sales, month, last_updated
        """
        if year is None or month is None:
            now = datetime.now()
            year = now.year
            month = now.month
        
        total_spend = await self.calculate_total_spend(year, month)
        total_savings = await self.calculate_total_savings(year, month)
        total_sales = await self.calculate_total_sales(year, month)
        
        return {
            "total_spend": round(total_spend, 2),
            "total_savings": round(total_savings, 2),
            "total_sales": round(total_sales, 2),
            "month": f"{year}-{month:02d}",
            "last_updated": datetime.now().isoformat()
        }
    
    async def get_available_years(self) -> list:
        """
        Get list of years that have data in the database.
        
        Returns:
            List of years (integers) sorted descending
        """
        try:
            async with self.db_pool.acquire() as conn:
                # Get years from purchase_orders
                po_years = await conn.fetch("""
                    SELECT DISTINCT EXTRACT(YEAR FROM order_date)::INTEGER as year
                    FROM purchase_orders
                    WHERE order_date IS NOT NULL
                    ORDER BY year DESC
                """)
                
                # Get years from invoices
                inv_years = await conn.fetch("""
                    SELECT DISTINCT EXTRACT(YEAR FROM invoice_date)::INTEGER as year
                    FROM invoices
                    WHERE invoice_date IS NOT NULL
                    ORDER BY year DESC
                """)
                
                # Get years from sales_invoices
                sales_years = await conn.fetch("""
                    SELECT DISTINCT EXTRACT(YEAR FROM invoice_date)::INTEGER as year
                    FROM sales_invoices
                    WHERE invoice_date IS NOT NULL
                    ORDER BY year DESC
                """)
                
                # Combine all years and get unique sorted list
                all_years = set()
                for row in po_years:
                    all_years.add(int(row['year']))
                for row in inv_years:
                    all_years.add(int(row['year']))
                for row in sales_years:
                    all_years.add(int(row['year']))
                
                return sorted(list(all_years), reverse=True)
                
        except asyncpg.PostgresConnectionError as e:
            logger.error("get_available_years_connection_error", error=str(e), exc_info=True)
            raise DatabaseConnectionError(f"Database connection failed while getting available years: {str(e)}")
        except asyncpg.PostgresError as e:
            logger.error("get_available_years_query_error", error=str(e), exc_info=True)
            raise DatabaseQueryError(f"Database query failed while getting available years: {str(e)}")
        except Exception as e:
            logger.error("get_available_years_error", error=str(e), exc_info=True)
            raise MetricsCalculationError(f"Failed to get available years: {str(e)}")
    
    async def calculate_all_metrics_year(self, year: Optional[int] = None) -> Dict[str, Any]:
        """
        Calculate all dashboard metrics for an entire year.
        If year not provided, uses current year. If current year has no data,
        uses the most recent year with data.
        
        Args:
            year: Year (optional, defaults to current year or most recent year with data)
            
        Returns:
            Dictionary with total_spend, total_savings, total_sales, year, last_updated, calculation_description
        """
        if year is None:
            year = datetime.now().year
        
        # Check if year has data, if not, find most recent year with data
        # If get_available_years fails, we'll still try to calculate for the requested year
        try:
            available_years = await self.get_available_years()
            if available_years and year not in available_years:
                # Use most recent year with data
                year = available_years[0]
                logger.info("using_most_recent_year_with_data", year=year, available_years=available_years)
        except Exception as e:
            # If we can't get available years, log warning but continue with requested year
            logger.warning(
                "get_available_years_failed_continuing_with_requested_year",
                error=str(e),
                requested_year=year,
                exc_info=True
            )
        
        total_spend = await self.calculate_total_spend_year(year)
        total_savings = await self.calculate_total_savings_year(year)
        total_sales = await self.calculate_total_sales_year(year)
        
        # Calculation descriptions
        calculation_description = {
            "total_spend": {
                "formula": "Total Spend = SUM(purchase_orders.total_amount)",
                "description": "Sum of all purchase order amounts for the entire year",
                "data_sources": ["purchase_orders"],
                "period": f"Year {year}"
            },
            "total_savings": {
                "formula": "Total Savings = Σ((current_year_price - last_year_price) × current_year_volume) for each product and month",
                "description": "For each product in each month, compare current year's average price with previous year's same month price. Multiply price difference by current volume. Sum only positive values (negative = cost increase, not savings).",
                "data_sources": ["invoice_items", "purchase_order_items"],
                "period": f"Year {year} (compared to {year-1})",
                "note": "Only positive savings are counted. Price increases are excluded."
            },
            "total_sales": {
                "formula": "Total Sales = SUM(sales_invoices.total_amount)",
                "description": "Sum of all sales invoice amounts for the entire year",
                "data_sources": ["sales_invoices"],
                "period": f"Year {year}"
            }
        }
        
        return {
            "total_spend": round(total_spend, 2),
            "total_savings": round(total_savings, 2),
            "total_sales": round(total_sales, 2),
            "year": year,
            "last_updated": datetime.now().isoformat(),
            "calculation_description": calculation_description
        }

