"""
Simple query handler for testing - queries database directly without LLM.
This is a temporary handler for testing purposes.
"""
from typing import Dict, Any
import asyncpg
import structlog

logger = structlog.get_logger(__name__)


class SimpleQueryHandler:
    """
    Simple query handler that processes queries directly against the database.
    Used for testing before full LLM integration.
    """
    
    def __init__(self, database_url: str):
        """
        Initialize simple query handler.
        
        Args:
            database_url: PostgreSQL connection string
        """
        self.database_url = database_url
    
    async def process_query(self, query: str) -> Dict[str, Any]:
        """
        Process query by analyzing keywords and executing SQL.
        
        Args:
            query: User query text
            
        Returns:
            Response dictionary
        """
        query_lower = query.lower()
        
        try:
            # Connect to database
            conn = await asyncpg.connect(self.database_url)
            
            try:
                # Simple keyword-based query routing
                if any(word in query_lower for word in ["total", "sum", "spend", "spending"]):
                    result = await self._get_total_spend(conn)
                    return {
                        "response": f"The total procurement spend is **${result:,.2f}** across all purchase orders.",
                        "query_type": "math"
                    }
                
                elif any(word in query_lower for word in ["supplier", "suppliers", "vendor"]):
                    if "top" in query_lower or "best" in query_lower:
                        result = await self._get_top_suppliers(conn)
                        return {
                            "response": result,
                            "query_type": "general"
                        }
                    else:
                        count = await self._get_supplier_count(conn)
                        return {
                            "response": f"There are **{count:,}** suppliers in the database.",
                            "query_type": "general"
                        }
                
                elif any(word in query_lower for word in ["product", "products", "item", "items"]):
                    if "most" in query_lower or "frequent" in query_lower or "ordered" in query_lower:
                        result = await self._get_top_products(conn)
                        return {
                            "response": result,
                            "query_type": "general"
                        }
                    else:
                        count = await self._get_product_count(conn)
                        return {
                            "response": f"There are **{count:,}** products in the catalog.",
                            "query_type": "general"
                        }
                
                elif any(word in query_lower for word in ["department", "departments"]):
                    if "spend" in query_lower or "spending" in query_lower:
                        result = await self._get_department_spending(conn)
                        return {
                            "response": result,
                            "query_type": "math"
                        }
                    else:
                        count = await self._get_department_count(conn)
                        return {
                            "response": f"There are **{count:,}** departments in the organization.",
                            "query_type": "general"
                        }
                
                elif any(word in query_lower for word in ["order", "orders", "purchase order", "po"]):
                    count = await self._get_order_count(conn)
                    return {
                        "response": f"There are **{count:,}** purchase orders in the system.",
                        "query_type": "general"
                    }
                
                elif any(word in query_lower for word in ["invoice", "invoices"]):
                    count = await self._get_invoice_count(conn)
                    return {
                        "response": f"There are **{count:,}** invoices in the system.",
                        "query_type": "general"
                    }
                
                elif any(word in query_lower for word in ["average", "avg", "mean"]):
                    if "order" in query_lower:
                        result = await self._get_avg_order_value(conn)
                        return {
                            "response": f"The average order value is **${result:,.2f}**.",
                            "query_type": "math"
                        }
                
                else:
                    return {
                        "response": f"I received your query: \"{query}\"\n\nI can help you with:\n• Total procurement spend\n• Supplier information\n• Product details\n• Department spending\n• Purchase orders and invoices\n• Calculations and averages\n\nTry asking: \"What's the total procurement spend?\" or \"Show me top suppliers\"",
                        "query_type": "general"
                    }
            
            finally:
                await conn.close()
        
        except Exception as e:
            logger.error("simple_query_error", error=str(e), exc_info=True)
            return {
                "response": f"Error processing query: {str(e)}",
                "query_type": "error"
            }
    
    async def _get_total_spend(self, conn) -> float:
        """Get total procurement spend."""
        result = await conn.fetchval("SELECT COALESCE(SUM(total_amount), 0) FROM purchase_orders")
        return float(result)
    
    async def _get_supplier_count(self, conn) -> int:
        """Get supplier count."""
        return await conn.fetchval("SELECT COUNT(*) FROM suppliers")
    
    async def _get_product_count(self, conn) -> int:
        """Get product count."""
        return await conn.fetchval("SELECT COUNT(*) FROM products")
    
    async def _get_department_count(self, conn) -> int:
        """Get department count."""
        return await conn.fetchval("SELECT COUNT(*) FROM departments")
    
    async def _get_order_count(self, conn) -> int:
        """Get purchase order count."""
        return await conn.fetchval("SELECT COUNT(*) FROM purchase_orders")
    
    async def _get_invoice_count(self, conn) -> int:
        """Get invoice count."""
        return await conn.fetchval("SELECT COUNT(*) FROM invoices")
    
    async def _get_avg_order_value(self, conn) -> float:
        """Get average order value."""
        result = await conn.fetchval("SELECT COALESCE(AVG(total_amount), 0) FROM purchase_orders")
        return float(result)
    
    async def _get_top_suppliers(self, conn) -> str:
        """Get top suppliers by spend."""
        rows = await conn.fetch("""
            SELECT 
                s.company_name,
                COUNT(DISTINCT po.po_id) as order_count,
                COALESCE(SUM(po.total_amount), 0) as total_spend
            FROM suppliers s
            LEFT JOIN purchase_orders po ON s.supplier_id = po.supplier_id
            GROUP BY s.supplier_id, s.company_name
            ORDER BY total_spend DESC
            LIMIT 5
        """)
        
        if not rows:
            return "No supplier data available."
        
        response = "**Top 5 Suppliers by Total Spend:**\n\n"
        for i, row in enumerate(rows, 1):
            response += f"{i}. **{row['company_name']}** - ${row['total_spend']:,.2f} ({row['order_count']} orders)\n"
        
        return response
    
    async def _get_top_products(self, conn) -> str:
        """Get top products by order frequency."""
        rows = await conn.fetch("""
            SELECT 
                p.product_name,
                COUNT(DISTINCT poi.po_id) as times_ordered,
                SUM(poi.quantity) as total_quantity
            FROM products p
            JOIN purchase_order_items poi ON p.product_id = poi.product_id
            GROUP BY p.product_id, p.product_name
            ORDER BY times_ordered DESC, total_quantity DESC
            LIMIT 5
        """)
        
        if not rows:
            return "No product data available."
        
        response = "**Most Frequently Ordered Products:**\n\n"
        for i, row in enumerate(rows, 1):
            response += f"{i}. **{row['product_name']}** - {row['times_ordered']} orders, {row['total_quantity']} units\n"
        
        return response
    
    async def _get_department_spending(self, conn) -> str:
        """Get department spending summary."""
        rows = await conn.fetch("""
            SELECT 
                d.department_name,
                COUNT(DISTINCT po.po_id) as order_count,
                COALESCE(SUM(po.total_amount), 0) as total_spend
            FROM departments d
            LEFT JOIN purchase_orders po ON d.department_id = po.department_id
            GROUP BY d.department_id, d.department_name
            ORDER BY total_spend DESC
            LIMIT 5
        """)
        
        if not rows:
            return "No department spending data available."
        
        response = "**Top 5 Departments by Spending:**\n\n"
        for i, row in enumerate(rows, 1):
            response += f"{i}. **{row['department_name']}** - ${row['total_spend']:,.2f} ({row['order_count']} orders)\n"
        
        return response

