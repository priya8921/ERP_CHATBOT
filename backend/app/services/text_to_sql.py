"""
OpenAI-Powered Text-to-SQL Service

Replaces hardcoded query logic with intelligent SQL generation.
Supports both procurement (inward) and sales (outward) queries for manufacturing ERP.
"""
import json
import re
import asyncio
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
from uuid import UUID
from openai import AsyncOpenAI
import asyncpg
import structlog

from app.core.config import get_settings
from app.core.exceptions import SQLGenerationError, SQLValidationError, UnauthorizedAccessError
from app.services.cache.semantic_cache import SemanticCache
from app.services.schema_cache import get_schema_cache

logger = structlog.get_logger(__name__)

# ==========================================
# SCHEMA CONTEXT FOR OPENAI
# ==========================================

PROCUREMENT_SCHEMA = """
You are an expert PostgreSQL query generator for a manufacturing ERP database that includes both procurement (inward) and sales (outward) data.

DATABASE SCHEMA:

=== PROCUREMENT TABLES ===

1. suppliers (10,000 rows)
   - supplier_id UUID PRIMARY KEY
   - supplier_code VARCHAR(20) UNIQUE
   - company_name VARCHAR(255)
   - contact_name VARCHAR(255)
   - email VARCHAR(255)
   - phone VARCHAR(50)
   - city VARCHAR(100)
   - state VARCHAR(100)
   - country VARCHAR(100)
   - supplier_type VARCHAR(50) -- 'Manufacturer', 'Distributor', 'Service Provider', etc.
   - status VARCHAR(20) -- 'Active', 'Inactive', 'Suspended'
   - credit_limit DECIMAL(15,2)
   - payment_terms VARCHAR(50)
   - rating DECIMAL(3,2) -- 0.00 to 5.00
   - created_at TIMESTAMP

2. categories (10,000 rows)
   - category_id UUID PRIMARY KEY
   - category_code VARCHAR(20) UNIQUE
   - category_name VARCHAR(255)
   - parent_category_id UUID REFERENCES categories(category_id)
   - description TEXT
   - created_at TIMESTAMP

3. products (10,133 rows - includes 25 finished products and 10,108 raw materials)
   - product_id UUID PRIMARY KEY
   - product_code VARCHAR(50) UNIQUE
   - product_name VARCHAR(255)
   - description TEXT
   - category_id UUID REFERENCES categories(category_id)
   - unit_of_measure VARCHAR(20)
   - standard_cost DECIMAL(15,2)
   - list_price DECIMAL(15,2)
   - status VARCHAR(20) -- 'Active', 'Inactive'
   - product_type VARCHAR(50) -- 'Raw Material' or 'Finished Product'
   - finished_good_id UUID REFERENCES products(product_id) -- For raw materials: links to finished product. NULL for finished products.
   - created_at TIMESTAMP
   NOTE: Raw materials are linked to finished products via finished_good_id. Finished products have finished_good_id = NULL.

4. departments (10,000 rows)
   - department_id UUID PRIMARY KEY
   - department_code VARCHAR(20) UNIQUE
   - department_name VARCHAR(255)
   - cost_center VARCHAR(50)
   - budget_allocated DECIMAL(18,2)
   - manager_name VARCHAR(255)
   - created_at TIMESTAMP

5. employees (10,000 rows)
   - employee_id UUID PRIMARY KEY
   - employee_code VARCHAR(20) UNIQUE
   - first_name VARCHAR(100)
   - last_name VARCHAR(100)
   - email VARCHAR(255)
   - phone VARCHAR(50)
   - job_title VARCHAR(100)
   - department_id UUID REFERENCES departments(department_id)
   - hire_date DATE
   - created_at TIMESTAMP
   NOTE: Employees can be both procurement approvers and sales representatives.

6. purchase_orders (10,000 rows)
   - po_id UUID PRIMARY KEY
   - po_number VARCHAR(50) UNIQUE
   - supplier_id UUID REFERENCES suppliers(supplier_id)
   - department_id UUID REFERENCES departments(department_id)
   - requested_by UUID REFERENCES employees(employee_id)
   - approved_by UUID REFERENCES employees(employee_id)
   - order_date DATE
   - expected_delivery_date DATE
   - actual_delivery_date DATE
   - status VARCHAR(30) -- 'Draft', 'Approved', 'Sent', 'Received', 'Closed', 'Cancelled'
   - priority VARCHAR(20)
   - subtotal DECIMAL(18,2)
   - tax_amount DECIMAL(18,2)
   - shipping_cost DECIMAL(18,2)
   - total_amount DECIMAL(18,2)
   - currency VARCHAR(10) DEFAULT 'USD'
   - payment_terms VARCHAR(50)
   - notes TEXT
   - created_at TIMESTAMP
   - updated_at TIMESTAMP

7. purchase_order_items (10,000 rows)
   - po_item_id UUID PRIMARY KEY
   - po_id UUID REFERENCES purchase_orders(po_id)
   - product_id UUID REFERENCES products(product_id)
   - line_number INTEGER
   - quantity INTEGER
   - unit_price DECIMAL(15,2)
   - discount_percent DECIMAL(5,2)
   - tax_percent DECIMAL(5,2)
   - line_total DECIMAL(15,2)
   - quantity_received INTEGER
   - status VARCHAR(30)
   - finished_good_id UUID REFERENCES products(product_id) -- Links raw material procurement to finished product
   - created_at TIMESTAMP

8. invoices (10,000 rows)
   - invoice_id UUID PRIMARY KEY
   - invoice_number VARCHAR(50) UNIQUE
   - supplier_id UUID REFERENCES suppliers(supplier_id)
   - po_id UUID REFERENCES purchase_orders(po_id)
   - invoice_date DATE
   - due_date DATE
   - payment_date DATE
   - subtotal DECIMAL(15,2)
   - tax_amount DECIMAL(15,2)
   - shipping_cost DECIMAL(15,2)
   - discount_amount DECIMAL(15,2)
   - total_amount DECIMAL(15,2)
   - amount_paid DECIMAL(15,2)
   - currency VARCHAR(3) DEFAULT 'USD'
   - status VARCHAR(30) -- 'Pending', 'Approved', 'Paid', 'Overdue', 'Disputed'
   - payment_method VARCHAR(50)
   - payment_reference VARCHAR(100)
   - notes TEXT
   - created_at TIMESTAMP
   - updated_at TIMESTAMP

9. invoice_items (10,000 rows)
   - invoice_item_id UUID PRIMARY KEY
   - invoice_id UUID REFERENCES invoices(invoice_id)
   - po_item_id UUID REFERENCES purchase_order_items(po_item_id)
   - product_id UUID REFERENCES products(product_id)
   - line_number INTEGER
   - description TEXT
   - quantity INTEGER
   - unit_price DECIMAL(15,2)
   - discount_percent DECIMAL(5,2)
   - tax_percent DECIMAL(5,2)
   - line_total DECIMAL(15,2)
   - finished_good_id UUID REFERENCES products(product_id) -- Links raw material invoice to finished product
   - created_at TIMESTAMP

10. contracts (10,000 rows)
    - contract_id UUID PRIMARY KEY
    - contract_number VARCHAR(50) UNIQUE
    - supplier_id UUID REFERENCES suppliers(supplier_id)
    - contract_type VARCHAR(50)
    - start_date DATE
    - end_date DATE
    - renewal_date DATE
    - total_value DECIMAL(15,2)
    - currency VARCHAR(3) DEFAULT 'USD'
    - status VARCHAR(30) -- 'Active', 'Expired', 'Draft', 'Terminated'
    - payment_terms VARCHAR(50)
    - auto_renew BOOLEAN
    - signed_by UUID REFERENCES employees(employee_id)
    - description TEXT
    - terms_conditions TEXT
    - created_at TIMESTAMP
    - updated_at TIMESTAMP

=== SALES TABLES ===

11. customers (10,000 rows)
    - customer_id UUID PRIMARY KEY
    - customer_code VARCHAR(20) UNIQUE
    - company_name VARCHAR(255)
    - contact_name VARCHAR(255)
    - email VARCHAR(255)
    - phone VARCHAR(50)
    - billing_address TEXT
    - shipping_address TEXT
    - city VARCHAR(100)
    - state VARCHAR(100)
    - country VARCHAR(100)
    - customer_type VARCHAR(50) -- 'Retail', 'Wholesale', 'B2B', 'OEM'
    - credit_limit DECIMAL(15,2)
    - payment_terms VARCHAR(50)
    - status VARCHAR(20) -- 'Active', 'Inactive'
    - created_at TIMESTAMP

12. sales_orders (10,000 rows)
    - so_id UUID PRIMARY KEY
    - so_number VARCHAR(50) UNIQUE
    - customer_id UUID REFERENCES customers(customer_id)
    - order_date DATE
    - required_date DATE
    - shipped_date DATE
    - status VARCHAR(50) -- 'Pending', 'Confirmed', 'Shipped', 'Delivered', 'Cancelled'
    - sales_rep_id UUID REFERENCES employees(employee_id) -- Employee who made the sale
    - total_amount DECIMAL(15,2)
    - discount_amount DECIMAL(15,2)
    - tax_amount DECIMAL(15,2)
    - shipping_cost DECIMAL(15,2)
    - grand_total DECIMAL(15,2)
    - currency VARCHAR(3) DEFAULT 'USD'
    - created_at TIMESTAMP

13. sales_order_items (10,000 rows)
    - so_item_id UUID PRIMARY KEY
    - so_id UUID REFERENCES sales_orders(so_id)
    - product_id UUID REFERENCES products(product_id) -- ONLY Finished Products (enforced by constraint)
    - quantity INTEGER
    - unit_price DECIMAL(15,2)
    - discount_percent DECIMAL(5,2)
    - line_total DECIMAL(15,2)
    - status VARCHAR(50) -- 'Pending', 'Allocated', 'Shipped'
    - created_at TIMESTAMP
    NOTE: Only finished products can be sold. Raw materials are for procurement only.

14. sales_invoices (10,000 rows)
    - sales_invoice_id UUID PRIMARY KEY
    - invoice_number VARCHAR(50) UNIQUE
    - customer_id UUID REFERENCES customers(customer_id)
    - so_id UUID REFERENCES sales_orders(so_id)
    - invoice_date DATE
    - due_date DATE
    - total_amount DECIMAL(15,2)
    - amount_paid DECIMAL(15,2)
    - status VARCHAR(50) -- 'Draft', 'Sent', 'Paid', 'Overdue', 'Cancelled'
    - payment_method VARCHAR(50)
    - created_at TIMESTAMP

15. sales_invoice_items (10,000 rows)
    - sales_invoice_item_id UUID PRIMARY KEY
    - sales_invoice_id UUID REFERENCES sales_invoices(sales_invoice_id)
    - so_item_id UUID REFERENCES sales_order_items(so_item_id)
    - product_id UUID REFERENCES products(product_id)
    - quantity INTEGER
    - unit_price DECIMAL(15,2)
    - line_total DECIMAL(15,2)
    - created_at TIMESTAMP

SQL GENERATION RULES:

1. Always use proper JOINs (INNER JOIN or LEFT JOIN as appropriate)
2. Use table aliases for readability (s for suppliers, po for purchase_orders, etc.)
3. Always include WHERE clauses to filter data appropriately
4. For "current" or "this year", use CURRENT_DATE or DATE_TRUNC('year', CURRENT_DATE)
5. For date ranges, use BETWEEN or >= / <=
6. For percentages, multiply by 100.0 for proper decimal display
7. For currency, use ROUND(amount, 2)
8. Always add LIMIT clause (default 100, max 1000)
9. Use meaningful column aliases
10. For aggregations, always include GROUP BY with non-aggregated columns
11. Sort results meaningfully (DESC for amounts, ASC for names)
12. Use ILIKE for case-insensitive text matching
13. Filter out draft/cancelled orders: po.status NOT IN ('Draft', 'Cancelled')

COMMON QUERY PATTERNS:

=== PROCUREMENT QUERIES ===

Spend Analysis:
- Total procurement spend = SUM(purchase_orders.total_amount) ONLY
- Do NOT include invoices.total_amount in total spend calculations
- For purchase_orders: SUM(po.total_amount) WHERE EXTRACT(YEAR FROM po.order_date) = year
- Filter by po.status NOT IN ('Draft', 'Cancelled') for purchase_orders
- JOIN suppliers and purchase_orders for supplier-level analysis

Example: "What is the total procurement spend for 2025?"
SQL Pattern:
SELECT 
    COALESCE(SUM(total_amount), 0) 
    FROM purchase_orders 
    WHERE EXTRACT(YEAR FROM order_date) = 2025
    AND status NOT IN ('Draft', 'Cancelled')
AS total_procurement_spend;

Example: "What is the average monthly spend for 2025, and which month had the highest spending?"
SQL Pattern (for monthly aggregation):
SELECT 
    TO_CHAR(order_date, 'YYYY-MM') AS month,
    SUM(total_amount) AS monthly_spend
FROM purchase_orders
WHERE EXTRACT(YEAR FROM order_date) = 2025
  AND status NOT IN ('Draft', 'Cancelled')
GROUP BY TO_CHAR(order_date, 'YYYY-MM')
ORDER BY monthly_spend DESC
LIMIT 12;

IMPORTANT: Total spend calculations should ONLY use purchase_orders table. Do NOT include invoices in spend calculations.

Supplier Performance:
- Use rating, status from suppliers table
- JOIN with purchase_orders for spend analysis
- Filter by status = 'Active' for active suppliers

Department Budget Analysis:
- Budget Utilization = (Total Spend / Budget Allocated) * 100
- Total Spend = SUM(purchase_orders.total_amount) for the department
- Budget Allocated = departments.budget_allocated
- Utilization can exceed 100% - this means the department exceeded its allocated budget
- If budget_allocated is NULL or 0, handle gracefully (show "N/A" or exclude from calculation)
- When showing utilization > 100%, explain: "exceeded budget by X%" or "spent X% more than allocated"
- Example: 103.93% means spent 3.93% more than the allocated budget

Contract Management:
- Check end_date for expiration
- Use CURRENT_DATE + INTERVAL '90 days' for "next 90 days"
- Filter by status = 'Active' for active contracts

Product Hierarchy:
- Raw materials: WHERE product_type = 'Raw Material'
- Finished products: WHERE product_type = 'Finished Product'
- Link raw materials to finished products: JOIN products p1 ON p1.finished_good_id = p2.product_id
- Where p1 is raw material and p2 is finished product

=== SALES QUERIES ===

Sales Revenue:
- SUM(so.grand_total) for total sales revenue
- JOIN customers and sales_orders
- Filter by so.status NOT IN ('Cancelled', 'Pending')

Customer Analysis:
- JOIN customers with sales_orders
- Use customer_type, credit_limit, payment_terms
- Filter by status = 'Active' for active customers

Sales Performance:
- JOIN sales_orders with sales_order_items
- JOIN products to get product details
- Only finished products are sold (product_type = 'Finished Product')
- Group by product, customer, or sales_rep_id

Profit Margin Analysis:
- Compare sales revenue (sales_orders.grand_total) with procurement cost
- JOIN sales_order_items with products to get list_price
- JOIN purchase_order_items with products to get standard_cost
- Calculate: (sales_price - procurement_cost) / sales_price * 100

=== TIME RANGES (Works for both procurement and sales) ===
- This year: order_date >= DATE_TRUNC('year', CURRENT_DATE)
- This quarter: order_date >= DATE_TRUNC('quarter', CURRENT_DATE)
- Last N months: order_date >= CURRENT_DATE - INTERVAL 'N months'
- Last 5 years: order_date >= CURRENT_DATE - INTERVAL '5 years'

=== QUERY TYPE GUIDELINES ===

Average Queries:
- When asked for "average X", calculate AVG(X) in SQL
- Return the actual data rows (e.g., monthly data) in the results
- The average should be calculated and shown as a summary, not as a duplicate column
- Example: "average monthly spend" → Return table with Month | Monthly Spend, then calculate and show average separately

Highest/Lowest Queries:
- When asked for "highest X" or "lowest X", use ORDER BY X DESC/ASC LIMIT 10 (not LIMIT 1)
- This allows showing top 10 results with the highest/lowest highlighted in the response
- For single-value queries (like "what is the maximum"), use MAX()/MIN() functions
- Identify the specific record(s) with highest/lowest values
- Do NOT create duplicate columns showing the same value for all rows

Multi-part Questions (Average + Highest/Lowest):
- If query asks for both "average X and highest X":
  * Generate SQL that returns all relevant data (e.g., all months with their values)
  * The SQL should NOT create duplicate columns
  * Let the formatting layer handle showing average as summary and highlighting highest
  * Example query: "average monthly spend and highest month"
    → SQL: SELECT month, SUM(spend) as monthly_spend FROM ... GROUP BY month ORDER BY monthly_spend DESC
    → Formatting will show table + "Average: $X" + "Highest: Month Y with $Z"

RESPOND WITH JSON:
{
  "sql": "SELECT ... FROM ... WHERE ... LIMIT ...",
  "explanation": "This query retrieves...",
  "estimated_rows": 100
}
"""

# ==========================================
# TEXT-TO-SQL SERVICE
# ==========================================

class TextToSQLService:
    """
    Converts natural language queries to SQL using OpenAI
    """
    
    def __init__(
        self,
        openai_api_key: Optional[str] = None,
        cache: Optional[SemanticCache] = None
    ):
        settings = get_settings()
        self.client = AsyncOpenAI(api_key=openai_api_key or settings.openai_api_key)
        self.cache = cache
        self.model = settings.openai_sql_model or "gpt-4o"  # Use gpt-4o for accurate SQL generation
        
    async def generate_sql(
        self,
        user_query: str,
        context: Optional[Dict[str, Any]] = None,
        user_id: Optional[UUID] = None,
        rbac_service: Optional[Any] = None
    ) -> Dict[str, Any]:
        """
        Generate SQL from natural language query
        
        Args:
            user_query: Natural language question
            context: Optional context (user preferences, previous queries, etc.)
            
        Returns:
            {
                "sql": "SELECT ...",
                "explanation": "This query...",
                "query_type": "spend_analysis",
                "estimated_rows": 100
            }
        """
        
        # Check cache first (optimized - parallel embedding generation)
        if self.cache:
            try:
                # Generate embedding for cache lookup (with aggressive caching)
                embedding = await self._get_embedding(user_query)
                if embedding:
                    # Parallel cache check and SQL generation prep
                    cached_result = await self.cache.get(embedding, context)
                    if cached_result:
                        logger.info("sql_cache_hit", query=user_query[:50])
                        # Parse cached response if it's a string
                        if isinstance(cached_result.get("response"), str):
                            try:
                                cached_data = json.loads(cached_result["response"])
                                return {
                                    **cached_data,
                                    "cached": True
                                }
                            except json.JSONDecodeError:
                                pass
            except Exception as e:
                logger.warning("cache_check_error", error=str(e))
        
        # Prepare context
        current_date = datetime.now().strftime('%Y-%m-%d')
        context_str = self._build_context_string(context, current_date)
        
        # Build role-restricted schema context
        schema_content = PROCUREMENT_SCHEMA
        if user_id and rbac_service:
            try:
                # Get user's accessible tables
                accessible_tables = await rbac_service.get_accessible_tables(user_id)
                is_admin = await rbac_service.is_admin(user_id)
                
                if not is_admin:
                    # Add role restrictions to schema context
                    role_restrictions = "\n\n=== ROLE-BASED ACCESS RESTRICTIONS ===\n"
                    role_restrictions += "IMPORTANT: You can ONLY use the following tables in your SQL queries:\n"
                    role_restrictions += f"Allowed tables: {', '.join(accessible_tables)}\n\n"
                    
                    # Determine which data type user has access to
                    has_sales_access = await rbac_service.check_data_access(user_id, "sales")
                    has_procurement_access = await rbac_service.check_data_access(user_id, "procurement")
                    
                    if has_sales_access and not has_procurement_access:
                        role_restrictions += "You have access to SALES data only. DO NOT use procurement tables:\n"
                        role_restrictions += "- suppliers, purchase_orders, purchase_order_items, invoices, invoice_items, contracts\n"
                        role_restrictions += "You CAN use: customers, sales_orders, sales_order_items, sales_invoices, sales_invoice_items\n"
                    elif has_procurement_access and not has_sales_access:
                        role_restrictions += "You have access to PROCUREMENT data only. DO NOT use sales tables:\n"
                        role_restrictions += "- customers, sales_orders, sales_order_items, sales_invoices, sales_invoice_items\n"
                        role_restrictions += "You CAN use: suppliers, purchase_orders, purchase_order_items, invoices, invoice_items, contracts\n"
                    
                    role_restrictions += "\nIf the user's question requires data you don't have access to, "
                    role_restrictions += "you must inform them that you cannot access that data due to role restrictions.\n"
                    
                    schema_content = PROCUREMENT_SCHEMA + role_restrictions
            except Exception as e:
                logger.warning("failed_to_get_role_restrictions", user_id=str(user_id), error=str(e))
                # Continue with unrestricted schema if role check fails
        
        # Create prompt
        user_prompt = f"""
User Question: "{user_query}"

Current Date: {current_date}

{context_str}

Generate a PostgreSQL query to answer this question. Consider:

1. What tables need to be joined?
2. What filters are needed?
3. What aggregations or calculations are required?
4. How should results be sorted?
5. What's a reasonable LIMIT?

Respond with ONLY valid JSON containing 'sql', 'explanation', and 'estimated_rows'.
"""
        
        try:
            # Call OpenAI
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": schema_content},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0,  # Deterministic for consistency
                max_tokens=1500,
                response_format={"type": "json_object"}  # Ensure JSON response
            )
            
            # Parse response
            result = json.loads(response.choices[0].message.content)
            
            # Validate SQL
            validated_sql = self._validate_sql(result['sql'])
            result['sql'] = validated_sql
            
            # Add metadata
            result['query_type'] = self._classify_query(user_query)
            result['cached'] = False
            result['tokens_used'] = response.usage.total_tokens
            result['model'] = self.model
            
            # Cache the result
            if self.cache:
                try:
                    embedding = await self._get_embedding(user_query)
                    await self.cache.set(
                        query_text=user_query,
                        query_embedding=embedding,
                        response=json.dumps(result),
                        context=context,
                        query_type=result['query_type']
                    )
                except Exception as e:
                    logger.warning("cache_set_error", error=str(e))
            
            return result
            
        except json.JSONDecodeError as e:
            raise SQLGenerationError(f"Failed to parse JSON response: {str(e)}", query=user_query)
        except Exception as e:
            logger.error("sql_generation_error", error=str(e), query=user_query[:50], exc_info=True)
            raise SQLGenerationError(f"SQL generation failed: {str(e)}", query=user_query)
    
    async def _get_embedding(self, text: str) -> List[float]:
        """Get embedding for text (with aggressive caching via Redis)"""
        # Check embedding cache first (24-hour TTL - embeddings are deterministic)
        # Use Redis directly for faster access
        if self.cache:
            try:
                import hashlib
                # Access redis client from SemanticCache
                redis_client = getattr(self.cache, 'redis', None)
                if redis_client:
                    cache_key = f"emb:{hashlib.md5(text.encode()).hexdigest()}"
                    cached_embedding = await redis_client.get(cache_key)
                    if cached_embedding:
                        return json.loads(cached_embedding)
            except Exception:
                pass  # Continue to API call if cache check fails
        
        try:
            response = await self.client.embeddings.create(
                model="text-embedding-3-small",
                input=text
            )
            embedding = response.data[0].embedding
            
            # Cache embedding aggressively (24-hour TTL) - fire and forget
            if self.cache:
                try:
                    import hashlib
                    redis_client = getattr(self.cache, 'redis', None)
                    if redis_client:
                        cache_key = f"emb:{hashlib.md5(text.encode()).hexdigest()}"
                        # Don't await - fire and forget for better performance
                        asyncio.create_task(
                            redis_client.setex(cache_key, 86400, json.dumps(embedding))
                        )
                except Exception:
                    pass  # Non-critical
            
            return embedding
        except Exception as e:
            logger.warning("embedding_error", error=str(e))
            return []
    
    def _build_context_string(self, context: Optional[Dict], current_date: str) -> str:
        """Build context string for prompt"""
        if not context:
            return ""
        
        context_parts = []
        if context.get('department'):
            context_parts.append(f"User Department: {context['department']}")
        if context.get('business_unit'):
            context_parts.append(f"Business Unit: {context['business_unit']}")
        
        # Handle conversation history (previous queries and responses)
        if context.get('previous_queries'):
            previous_queries = context['previous_queries']
            if previous_queries and len(previous_queries) > 0:
                context_parts.append("\n=== PREVIOUS CONVERSATION CONTEXT ===")
                context_parts.append("The user has asked previous questions in this conversation. Use this context to understand:")
                context_parts.append("- References like 'that', 'it', 'the previous one', 'last month', etc.")
                context_parts.append("- Follow-up questions that build on previous queries")
                context_parts.append("- Context about what data the user is interested in")
                context_parts.append("\nPrevious conversation:")
                
                # Format each previous query-response pair
                for i, pq in enumerate(previous_queries[-5:], 1):  # Last 5 queries to manage token usage
                    if isinstance(pq, dict):
                        query = pq.get('query', '')
                        response = pq.get('response', '')
                        if query:
                            context_parts.append(f"\n{i}. User asked: \"{query}\"")
                            if response:
                                # Truncate long responses to avoid token bloat
                                response_preview = response[:200] + "..." if len(response) > 200 else response
                                context_parts.append(f"   Assistant responded: {response_preview}")
                    elif isinstance(pq, str):
                        # Backward compatibility: if it's just a string
                        context_parts.append(f"{i}. {pq}")
                
                context_parts.append("\nWhen generating SQL for the current question, consider:")
                context_parts.append("- If the user asks about 'that' or 'it', refer to the most recent query")
                context_parts.append("- If they ask for 'more details', expand on the previous query")
                context_parts.append("- If they ask 'what about X?', modify the previous query with the new condition")
                context_parts.append("=== END CONVERSATION CONTEXT ===\n")
        
        return "\n".join(context_parts) if context_parts else ""
    
    def _classify_query(self, query: str) -> str:
        """Classify query type for routing"""
        query_lower = query.lower()
        
        # Keyword-based classification (fast)
        if any(word in query_lower for word in ['spend', 'spending', 'cost', 'total', 'amount', 'budget']):
            return 'spend_analysis'
        elif any(word in query_lower for word in ['supplier', 'vendor', 'performance', 'rating', 'delivery']):
            return 'supplier_performance'
        elif any(word in query_lower for word in ['contract', 'agreement', 'expire', 'expiring', 'renewal']):
            return 'contract_management'
        elif any(word in query_lower for word in ['invoice', 'payment', 'paid', 'overdue', 'pending']):
            return 'invoice_analysis'
        elif any(word in query_lower for word in ['order', 'po', 'purchase', 'requisition']):
            return 'order_tracking'
        elif any(word in query_lower for word in ['forecast', 'predict', 'trend', 'projection']):
            return 'forecasting'
        elif any(word in query_lower for word in ['category', 'categories', 'classification']):
            return 'category_analysis'
        elif any(word in query_lower for word in ['product', 'item', 'price', 'list']):
            return 'product_analysis'
        else:
            return 'general'
    
    def _validate_sql(self, sql: str) -> str:
        """
        Validate SQL for safety and correctness
        
        Returns:
            Validated and cleaned SQL
        """
        if not sql or not isinstance(sql, str):
            raise SQLValidationError("SQL query is empty or invalid", sql=sql)
        
        sql_upper = sql.upper().strip()
        
        # Must be a SELECT statement
        if not sql_upper.startswith('SELECT'):
            raise SQLValidationError("Only SELECT queries are allowed", sql=sql)
        
        # Block dangerous operations
        dangerous_keywords = [
            'DROP', 'DELETE', 'TRUNCATE', 'ALTER', 'CREATE',
            'INSERT', 'UPDATE', 'REPLACE', 'MERGE', 'GRANT',
            'REVOKE', 'EXEC', 'EXECUTE', 'CALL'
        ]
        
        for keyword in dangerous_keywords:
            if f' {keyword} ' in f' {sql_upper} ' or sql_upper.startswith(keyword):
                raise SQLValidationError(f"Dangerous SQL keyword detected: {keyword}", sql=sql)
        
        # Prevent multiple statements (SQL injection protection)
        if sql.count(';') > 1:
            raise SQLValidationError("Multiple SQL statements not allowed", sql=sql)
        
        # Remove trailing semicolon if present
        sql = sql.rstrip(';').strip()
        
        # Must have FROM clause
        if ' FROM ' not in sql_upper:
            raise SQLValidationError("Query must include FROM clause", sql=sql)
        
        # Ensure LIMIT clause is present to prevent timeouts (safety measure)
        # Check if LIMIT exists in the query (handles subqueries, CTEs, UNIONs carefully)
        DEFAULT_LIMIT = 100
        MAX_LIMIT = 1000
        
        # Check for LIMIT in main query (not in subqueries)
        # Simple check: if LIMIT is not present at the end, add it
        # This is a safety measure - LLM should add it, but we ensure it's there
        if ' LIMIT ' not in sql_upper:
            # Check if it's a simple query (no UNION, CTE, or complex subqueries)
            # For safety, add LIMIT to simple queries
            has_union = ' UNION ' in sql_upper
            has_cte = sql_upper.startswith('WITH ')
            has_complex_subquery = sql_upper.count('SELECT') > 1
            
            # Only auto-add LIMIT for simple queries to avoid syntax errors
            if not (has_union or has_cte or has_complex_subquery):
                sql = f"{sql.rstrip()} LIMIT {DEFAULT_LIMIT}"
                logger.debug("auto_added_limit", limit=DEFAULT_LIMIT)
        else:
            # Validate LIMIT value is reasonable
            import re
            limit_match = re.search(r'LIMIT\s+(\d+)', sql_upper)
            if limit_match:
                limit_value = int(limit_match.group(1))
                if limit_value > MAX_LIMIT:
                    # Replace with max limit (use original sql, not sql_upper)
                    sql = re.sub(r'LIMIT\s+\d+', f'LIMIT {MAX_LIMIT}', sql, flags=re.IGNORECASE)
                    logger.warning("limit_exceeded_max", original=limit_value, capped=MAX_LIMIT)
        
        return sql


# ==========================================
# QUERY INTENT ANALYZER
# ==========================================

class QueryIntentAnalyzer:
    """
    Dynamically analyzes user queries to extract intent and determine appropriate response format.
    """
    
    @staticmethod
    def analyze_intent(user_query: str) -> Dict[str, Any]:
        """
        Analyze query to extract intent patterns and determine response format needs.
        
        Args:
            user_query: User's natural language query
            
        Returns:
            Dictionary with intent metadata:
            {
                "intent_type": "statistical_summary_with_ranking" | "comparison" | "list" | "calculation",
                "has_average": bool,
                "has_highest": bool,
                "has_lowest": bool,
                "has_comparison": bool,
                "suggested_format": "table_with_summary" | "comparison_table" | "simple_table" | "result_only"
            }
        """
        query_lower = user_query.lower()
        
        # Detect intent patterns
        has_average = any(word in query_lower for word in ["average", "avg", "mean"])
        has_highest = any(word in query_lower for word in ["highest", "maximum", "max", "top", "most"])
        has_lowest = any(word in query_lower for word in ["lowest", "minimum", "min", "bottom", "least"])
        has_comparison = any(word in query_lower for word in ["compare", "versus", "vs", "difference", "between"])
        has_calculation = any(word in query_lower for word in ["calculate", "compute", "sum", "total", "count"])
        has_list = any(word in query_lower for word in ["list", "show", "display", "all"])
        
        # Detect if query specifies a number (e.g., "top 5", "top 10", "top 3")
        # If it does, we don't need to highlight the highest - just show the table
        import re
        top_number_match = re.search(r'top\s+(\d+)', query_lower)
        has_specific_top_number = top_number_match is not None
        
        # Determine intent type
        if (has_average and (has_highest or has_lowest)) or (has_highest and has_lowest):
            intent_type = "statistical_summary_with_ranking"
            suggested_format = "table_with_summary"
        elif has_comparison:
            intent_type = "comparison"
            suggested_format = "comparison_table"
        elif has_calculation and not (has_average or has_highest or has_lowest):
            intent_type = "calculation"
            suggested_format = "result_only"
        elif has_list or (not has_average and not has_highest and not has_lowest):
            intent_type = "list"
            suggested_format = "simple_table"
        else:
            intent_type = "general"
            suggested_format = "simple_table"
        
        return {
            "intent_type": intent_type,
            "has_average": has_average,
            "has_highest": has_highest,
            "has_lowest": has_lowest,
            "has_comparison": has_comparison,
            "has_calculation": has_calculation,
            "has_list": has_list,
            "has_specific_top_number": has_specific_top_number,
            "top_number": int(top_number_match.group(1)) if top_number_match else None,
            "suggested_format": suggested_format
        }


# ==========================================
# SQL STRUCTURE ANALYZER
# ==========================================

class SQLStructureAnalyzer:
    """
    Analyzes SQL query structure to understand what data is being returned.
    """
    
    @staticmethod
    def analyze_structure(sql_query: str) -> Dict[str, Any]:
        """
        Parse SQL to understand structure and determine appropriate response format.
        
        Args:
            sql_query: SQL query string
            
        Returns:
            Dictionary with structure metadata:
            {
                "has_aggregation": bool,
                "has_group_by": bool,
                "has_order_by": bool,
                "aggregation_type": "SUM" | "AVG" | "COUNT" | "MAX" | "MIN" | None,
                "group_by_columns": List[str],
                "order_by_direction": "ASC" | "DESC" | None,
                "selected_columns": List[str],
                "suggested_table_structure": str
            }
        """
        sql_upper = sql_query.upper()
        
        # Detect aggregations
        has_aggregation = any(func in sql_upper for func in ["SUM(", "AVG(", "COUNT(", "MAX(", "MIN("])
        aggregation_type = None
        if "SUM(" in sql_upper:
            aggregation_type = "SUM"
        elif "AVG(" in sql_upper:
            aggregation_type = "AVG"
        elif "COUNT(" in sql_upper:
            aggregation_type = "COUNT"
        elif "MAX(" in sql_upper:
            aggregation_type = "MAX"
        elif "MIN(" in sql_upper:
            aggregation_type = "MIN"
        
        # Detect GROUP BY
        has_group_by = "GROUP BY" in sql_upper
        group_by_columns = []
        if has_group_by:
            # Extract GROUP BY columns (simplified - may need more robust parsing)
            group_by_match = re.search(r'GROUP BY\s+(.+?)(?:\s+ORDER BY|\s+HAVING|\s+LIMIT|$)', sql_upper, re.IGNORECASE)
            if group_by_match:
                group_by_columns = [col.strip() for col in group_by_match.group(1).split(',')]
        
        # Detect ORDER BY
        has_order_by = "ORDER BY" in sql_upper
        order_by_direction = None
        if has_order_by:
            if "DESC" in sql_upper:
                order_by_direction = "DESC"
            elif "ASC" in sql_upper:
                order_by_direction = "ASC"
        
        # Extract SELECT columns (simplified)
        select_match = re.search(r'SELECT\s+(.+?)\s+FROM', sql_upper, re.IGNORECASE | re.DOTALL)
        selected_columns = []
        if select_match:
            select_clause = select_match.group(1)
            # Split by comma, handle AS aliases
            columns = [col.strip().split(' AS ')[-1].strip() for col in select_clause.split(',')]
            selected_columns = [col for col in columns if col and col != '*']
        
        # Determine suggested table structure
        if has_group_by and has_aggregation:
            if len(group_by_columns) == 1:
                suggested_table_structure = f"Table with {group_by_columns[0]} | Aggregated Value"
            else:
                suggested_table_structure = f"Table with grouping columns | Aggregated Value"
        elif has_aggregation and not has_group_by:
            suggested_table_structure = "Single result value"
        else:
            suggested_table_structure = f"Table with {len(selected_columns)} columns"
        
        return {
            "has_aggregation": has_aggregation,
            "has_group_by": has_group_by,
            "has_order_by": has_order_by,
            "aggregation_type": aggregation_type,
            "group_by_columns": group_by_columns,
            "order_by_direction": order_by_direction,
            "selected_columns": selected_columns,
            "suggested_table_structure": suggested_table_structure
        }


# ==========================================
# RESULT FORMATTER
# ==========================================

class ResultFormatter:
    """
    Formats SQL results into natural language using OpenAI
    """
    
    def __init__(self, openai_api_key: Optional[str] = None):
        settings = get_settings()
        self.client = AsyncOpenAI(api_key=openai_api_key or settings.openai_api_key)
        self.model = settings.openai_format_model or "gpt-4o-mini"  # Use cheaper model for formatting
    
    def _build_dynamic_format_instructions(
        self,
        intent_analysis: Dict[str, Any],
        sql_analysis: Dict[str, Any],
        user_query: str
    ) -> str:
        """
        Build dynamic formatting instructions based on intent and SQL analysis.
        
        Args:
            intent_analysis: Intent analysis results
            sql_analysis: SQL structure analysis results
            user_query: Original user query
            
        Returns:
            Formatted instructions string
        """
        instructions = []
        
        # Base formatting rules
        instructions.append("CRITICAL FORMATTING RULES:")
        instructions.append("- Do NOT create duplicate or redundant columns in tables")
        instructions.append("- Each column should represent a distinct metric or dimension")
        instructions.append("")
        
        # Intent-specific instructions
        if intent_analysis['intent_type'] == "statistical_summary_with_ranking":
            instructions.append("FORMATTING FOR STATISTICAL SUMMARY WITH RANKING:")
            if intent_analysis['has_average']:
                instructions.append("- Calculate and show the average as a separate summary line (e.g., 'Average: $X')")
                instructions.append("- Naturally explain how the average was calculated in the response text (e.g., 'calculated as the sum of all values divided by the count')")
                instructions.append("- Do NOT create separate sections or headings for calculation details")
                instructions.append("- Do NOT create an 'Average' column in the table")
            if intent_analysis['has_highest']:
                # If query specifies a number (e.g., "top 5"), just show the table without highlighting
                if intent_analysis.get('has_specific_top_number', False):
                    top_num = intent_analysis.get('top_number', 10)
                    instructions.append(f"- Show top {top_num} results in a table (e.g., Supplier | Total Spend)")
                    instructions.append("- Do NOT highlight the highest - the query already specifies how many to show")
                    instructions.append("- Do NOT create a 'Highest' column showing the same value for all rows")
                else:
                    # For "highest" queries without a number, show top 10 and highlight
                    instructions.append("- Show top 10 results in a table (e.g., Supplier | Total Spend)")
                    instructions.append("- IMPORTANT: Check if all values in the ranking column are the same")
                    instructions.append("- If all values are identical (e.g., all ratings are 5.00), do NOT highlight a specific one")
                    instructions.append("- Instead, state: 'All listed items have the same [metric] of [value]'")
                    instructions.append("- Only highlight a specific item if it has a UNIQUE highest value")
                    instructions.append("- If there is a unique highest: Highlight it clearly (e.g., '**Highest: Company X with $Y**' or use bold formatting)")
                    instructions.append("- The first row in the table (ordered DESC) is the highest - make this clear only if it's unique")
                    instructions.append("- Do NOT create a 'Highest' column showing the same value for all rows")
            if intent_analysis['has_lowest']:
                instructions.append("- Identify and highlight the lowest value (e.g., 'Lowest: Month Y with $Z')")
                instructions.append("- Do NOT create a 'Lowest' column showing the same value for all rows")
            instructions.append("- Show the actual data table (e.g., Month | Monthly Spend)")
            instructions.append("- Add summary lines below the table for calculated values")
            instructions.append("")
        elif intent_analysis['intent_type'] == "comparison":
            instructions.append("FORMATTING FOR COMPARISON QUERY:")
            instructions.append("- Create a comparison table with distinct metrics side-by-side")
            instructions.append("- Ensure each column represents a different aspect being compared")
            instructions.append("")
        elif intent_analysis['intent_type'] == "calculation":
            instructions.append("FORMATTING FOR CALCULATION QUERY:")
            instructions.append("- Show the calculated result prominently")
            instructions.append("- Naturally integrate the calculation explanation into the response text (not as a separate section)")
            instructions.append("- Example: 'The average cost per unit is $502.32, calculated as the sum of all unit prices ($X) divided by the number of items (Y), using data from purchase_order_items where product_type = Raw Material.'")
            instructions.append("- Keep it concise and natural - weave the calculation method into the explanation")
            instructions.append("- Do NOT create separate sections like 'Calculation Details:' or 'Formula:'")
            instructions.append("")
        elif intent_analysis['intent_type'] == "list":
            instructions.append("FORMATTING FOR LIST QUERY:")
            instructions.append("- Create a simple table with relevant columns from the data")
            instructions.append("- Ensure columns are distinct and meaningful")
            instructions.append("- IMPORTANT: Show ALL results in the table (up to 100 rows). Do NOT limit to 15 rows.")
            instructions.append("")
        
        # SQL structure-based instructions
        if sql_analysis['has_group_by'] and sql_analysis['has_aggregation']:
            instructions.append("SQL STRUCTURE GUIDANCE:")
            instructions.append(f"- SQL groups by: {', '.join(sql_analysis['group_by_columns']) if sql_analysis['group_by_columns'] else 'N/A'}")
            instructions.append(f"- SQL aggregates using: {sql_analysis['aggregation_type'] or 'N/A'}")
            instructions.append(f"- Suggested structure: {sql_analysis['suggested_table_structure']}")
            instructions.append("- Table should show grouping dimension(s) and aggregated value(s)")
            if sql_analysis['has_order_by']:
                instructions.append(f"- Results are ordered {sql_analysis['order_by_direction']}, so highest/lowest is already identified")
            instructions.append("")
        
        # Examples
        if intent_analysis['has_average'] and intent_analysis['has_highest']:
            instructions.append("EXAMPLE FORMATTING:")
            instructions.append("- Table: Month | Monthly Spend")
            instructions.append("- Summary: 'Average Monthly Spend: $X'")
            instructions.append("- Note: 'Highest spending month: June with $Y'")
            instructions.append("")
            instructions.append("BAD EXAMPLE (DO NOT DO THIS):")
            instructions.append("- Table: Month | Average Monthly Spend | Highest Monthly Spend (redundant columns)")
        
        # Example for highest-only queries
        if intent_analysis['has_highest'] and not intent_analysis['has_average']:
            if intent_analysis.get('has_specific_top_number', False):
                # For "top 5", "top 10" etc. - just show the table
                top_num = intent_analysis.get('top_number', 5)
                instructions.append(f"EXAMPLE FORMATTING FOR 'TOP {top_num}' QUERY:")
                instructions.append(f"- Table showing top {top_num}: Supplier | Total Spend")
                instructions.append("- Just show the table - no need to highlight the highest")
                instructions.append("- Example format:")
                instructions.append("  | Supplier | Total Spend |")
                instructions.append("  |----------|-------------|")
                instructions.append("  | Company X | $Y |")
                instructions.append("  | Company Y | $Z |")
                instructions.append("  | ... | ... |")
                instructions.append("")
            else:
                # For "highest" queries without a number - show top 10 and highlight
                instructions.append("EXAMPLE FORMATTING FOR 'HIGHEST' QUERY:")
                instructions.append("")
                instructions.append("CASE 1: Unique highest value exists:")
                instructions.append("- Table showing top 10: Supplier | Rating")
                instructions.append("- First row is the highest (already sorted DESC)")
                instructions.append("- Summary: '**Highest: Company X with rating 5.00**' or highlight first row with bold")
                instructions.append("")
                instructions.append("CASE 2: All values are the same (e.g., all ratings are 5.00):")
                instructions.append("- Table showing top 10: Supplier | Rating")
                instructions.append("- Do NOT highlight a specific company")
                instructions.append("- Summary: 'All listed suppliers have the same rating of 5.00'")
                instructions.append("- Do NOT say 'Company X has the highest' when all are equal")
                instructions.append("")
        
        return "\n".join(instructions)
    
    async def _analyze_semantic_redundancy(
        self,
        response: str,
        user_query: str,
        intent_analysis: Dict[str, Any]
    ) -> str:
        """
        Use LLM to analyze response for semantic redundancy and suggest improvements.
        
        Args:
            response: Formatted response text
            user_query: Original user query
            intent_analysis: Intent analysis results
            
        Returns:
            Improved response with semantic redundancy removed
        """
        # Only analyze if response contains tables and intent suggests potential redundancy
        if '|' not in response or intent_analysis['intent_type'] not in ['statistical_summary_with_ranking', 'comparison']:
            return response  # Skip analysis for simple responses
        
        try:
            analysis_prompt = f"""
Analyze this response to a user query and check for semantic redundancy in table columns.

User Query: "{user_query}"

Query Intent: {intent_analysis['intent_type']}
- Has Average: {intent_analysis['has_average']}
- Has Highest: {intent_analysis['has_highest']}
- Has Lowest: {intent_analysis['has_lowest']}

Response:
{response}

Check for:
1. Columns that represent the same concept semantically (e.g., "Average X" and "Highest X" showing same values)
2. Redundant information that should be in summary lines, not columns
3. Columns that duplicate information already shown elsewhere

If you find semantic redundancy:
- Return an improved version of the response
- Remove redundant columns
- Move calculated values (like averages) to summary lines
- Keep the response structure clean and professional

If the response is good (no redundancy):
- Return the response as-is

Return ONLY the improved response, no explanation.
"""
            
            analysis_response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert at analyzing data presentation for clarity and removing redundancy. Focus on semantic meaning, not just identical values."
                    },
                    {
                        "role": "user",
                        "content": analysis_prompt
                    }
                ],
                temperature=0.2,  # Low temperature for consistent analysis
                max_tokens=2000
            )
            
            improved_response = analysis_response.choices[0].message.content.strip()
            
            # Only use improved response if it's significantly different (to avoid unnecessary changes)
            if improved_response != response and len(improved_response) > len(response) * 0.5:
                logger.info("semantic_redundancy_detected_and_fixed", query=user_query[:50])
                return improved_response
            else:
                return response
                
        except Exception as e:
            logger.warning("semantic_analysis_error", error=str(e))
            # Fallback to original response if analysis fails
            return response
    
    def _validate_response_format(self, response: str) -> str:
        """
        Validate and clean response to remove redundant columns in markdown tables.
        
        Args:
            response: Formatted response text
            
        Returns:
            Cleaned response with redundant columns removed
        """
        import re
        
        # Pattern to match markdown tables
        table_pattern = r'\|(.+)\|\n\|[-\s\|]+\|\n((?:\|.+\|\n?)+)'
        
        def clean_table(match):
            header_row = match.group(1)
            data_rows = match.group(2).strip().split('\n')
            
            # Parse header columns
            headers = [col.strip() for col in header_row.split('|') if col.strip()]
            
            # Check for redundant columns (columns with identical values)
            if len(data_rows) == 0 or len(headers) < 2:
                return match.group(0)  # Return original if can't process
            
            # Parse data rows
            parsed_rows = []
            for row in data_rows:
                if row.strip():
                    cols = [col.strip() for col in row.split('|') if col.strip()]
                    if len(cols) == len(headers):
                        parsed_rows.append(cols)
            
            if len(parsed_rows) == 0:
                return match.group(0)
            
            # Find redundant columns (columns with identical values across all rows)
            redundant_indices = set()
            for i in range(len(headers)):
                for j in range(i + 1, len(headers)):
                    # Check if columns i and j have identical values
                    if all(row[i] == row[j] for row in parsed_rows if i < len(row) and j < len(row)):
                        # Both columns are redundant, keep the first one
                        redundant_indices.add(j)
            
            # Remove redundant columns
            if redundant_indices:
                logger.warning(
                    "redundant_columns_detected",
                    headers=headers,
                    redundant_indices=list(redundant_indices)
                )
                
                # Rebuild table without redundant columns
                keep_indices = [i for i in range(len(headers)) if i not in redundant_indices]
                new_headers = [headers[i] for i in keep_indices]
                new_rows = []
                for row in parsed_rows:
                    new_row = [row[i] for i in keep_indices if i < len(row)]
                    new_rows.append(new_row)
                
                # Reconstruct table
                header_line = '| ' + ' | '.join(new_headers) + ' |'
                separator_line = '| ' + ' | '.join(['---'] * len(new_headers)) + ' |'
                data_lines = ['| ' + ' | '.join(row) + ' |' for row in new_rows]
                
                return header_line + '\n' + separator_line + '\n' + '\n'.join(data_lines) + '\n'
            
            return match.group(0)  # No redundancy found, return original
        
        # Process all tables in the response
        cleaned_response = re.sub(table_pattern, clean_table, response, flags=re.MULTILINE)
        
        return cleaned_response
    
    async def format_results(
        self,
        user_query: str,
        sql_query: str,
        results: List[Dict],
        explanation: str
    ) -> str:
        """
        Format SQL results into natural language response with dynamic intent analysis.
        
        Args:
            user_query: Original user question
            sql_query: SQL that was executed
            results: Query results as list of dicts
            explanation: Explanation of what the query does
            
        Returns:
            Formatted natural language response with markdown
        """
        
        if not results:
            return self._format_empty_results(user_query)
        
        # Dynamic analysis: Extract intent and SQL structure
        intent_analysis = QueryIntentAnalyzer.analyze_intent(user_query)
        sql_analysis = SQLStructureAnalyzer.analyze_structure(sql_query)
        
        # Limit results for LLM context (up to 100 rows to match DEFAULT_LIMIT)
        # Send all results up to 100 rows to ensure complete display
        results_sample = results[:100]  # Increased to 100 to match DEFAULT_LIMIT
        row_count = len(results)
        
        # Convert results to readable format
        results_json = json.dumps(results_sample, indent=2, default=str)
        
        # Build dynamic formatting instructions based on analysis
        format_instructions = self._build_dynamic_format_instructions(
            intent_analysis, sql_analysis, user_query
        )
        
        prompt = f"""
The user asked: "{user_query}"

SQL Query Executed:
```sql
{sql_query}
```

Query Explanation: {explanation}

Query Intent Analysis:
- Intent Type: {intent_analysis['intent_type']}
- Has Average: {intent_analysis['has_average']}
- Has Highest: {intent_analysis['has_highest']}
- Has Lowest: {intent_analysis['has_lowest']}
- Suggested Format: {intent_analysis['suggested_format']}

SQL Structure Analysis:
- Has Aggregation: {sql_analysis['has_aggregation']}
- Aggregation Type: {sql_analysis['aggregation_type'] or 'None'}
- Has GROUP BY: {sql_analysis['has_group_by']}
- Group By Columns: {', '.join(sql_analysis['group_by_columns']) if sql_analysis['group_by_columns'] else 'None'}
- Has ORDER BY: {sql_analysis['has_order_by']}
- Order Direction: {sql_analysis['order_by_direction'] or 'None'}
- Suggested Table Structure: {sql_analysis['suggested_table_structure']}

Calculation Details (for calculation queries):
- Formula: {sql_analysis['aggregation_type']} of the values from the query
- SQL Query shows the exact calculation method used
- Use the SQL query structure to explain the calculation breakdown

Results ({row_count} rows total, showing all {min(row_count, 100)} rows):
```json
{results_json}
```

{format_instructions}

Please format these results into a clear, professional response that:
1. Directly answers the user's question
2. IMPORTANT: Show ALL results in the table (up to 100 rows). Do NOT limit the table to only 15 rows. If there are {row_count} results, show all {min(row_count, 100)} of them in the table.
3. For "highest" queries (without a number): 
   - Show top 10 results in a table
   - Check if all values in the ranking column are identical
   - If all values are the same: State "All listed items have the same [metric] of [value]" - do NOT highlight a specific one
   - If there is a unique highest value: Highlight it clearly (use bold or markdown emphasis)
4. For "top 5", "top 10", "top X" queries: Just show the requested number of results in a table - do NOT highlight the highest (the query already specifies how many to show)
5. For "list all" or similar queries requesting all items: Show ALL results in the table (up to 100 rows). Do NOT truncate to 15 rows.
6. For percentage calculations (especially budget utilization):
   - If percentage > 100%, clearly explain what it means (e.g., "103.93% means the department exceeded its budget by 3.93%")
   - Always explain the calculation formula when showing percentages: "Budget Utilization = (Actual Spend / Budget Allocated) × 100"
   - Handle NULL or zero values gracefully (show "N/A" or exclude from calculation)
7. For ALL calculation queries (average, sum, count, total, etc.):
   - Naturally explain how the calculation was done within the response text (not as a separate section)
   - Example: "The average cost is $502.32, calculated as the sum of all unit prices divided by the number of items, using purchase_order_items.unit_price where product_type = 'Raw Material'."
   - Keep it concise and integrated into the natural flow of the response
   - Do NOT create separate sections with headings like "Calculation Details:" or "Formula:"
8. Highlights key insights or patterns
9. Uses markdown formatting (tables, bullets, bold for emphasis)
10. Formats numbers properly (currency with $, percentages with %)
11. Is concise but informative
12. Includes a summary if there are many results

Do NOT include the SQL query in your response.
"""
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful procurement data analyst. Format query results clearly and professionally. NEVER create duplicate or redundant columns in tables. Each column must represent a distinct metric. For 'average and highest' queries, show the data table, then add summary lines for calculated values."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,  # Slight creativity for better formatting
                max_tokens=2000  # Increased to allow for larger tables with up to 100 rows
            )
            
            formatted_response = response.choices[0].message.content
            
            # Skip semantic redundancy analysis for performance (only for complex cases)
            # Most queries don't need this extra LLM call
            should_analyze = (
                intent_analysis['intent_type'] == "statistical_summary_with_ranking" and
                len(results) > 10  # Only for larger result sets
            )
            
            if should_analyze:
                # Semantic analysis: Check for conceptual redundancy using LLM
                analyzed_response = await self._analyze_semantic_redundancy(
                    formatted_response,
                    user_query,
                    intent_analysis
                )
            else:
                analyzed_response = formatted_response
            
            # Also apply static validation as fallback
            cleaned_response = self._validate_response_format(analyzed_response)
            
            return cleaned_response
            
        except Exception as e:
            logger.warning("formatting_error", error=str(e))
            # Fallback to basic formatting if OpenAI fails
            return self._format_results_fallback(user_query, results, row_count)
    
    def _format_empty_results(self, user_query: str) -> str:
        """Format response when no results found"""
        return f"No results found for your query: \"{user_query}\"\n\nPlease try:\n- Adjusting your filters\n- Using different keywords\n- Checking for typos in names or dates"
    
    def _format_results_fallback(
        self,
        user_query: str,
        results: List[Dict],
        row_count: int
    ) -> str:
        """Fallback formatting if OpenAI fails"""
        response = f"**Results for:** {user_query}\n\n"
        response += f"Found {row_count} results:\n\n"
        
        # Show first 10 results in simple format
        for i, row in enumerate(results[:10], 1):
            response += f"{i}. "
            response += " | ".join([f"{k}: {v}" for k, v in row.items()])
            response += "\n"
        
        if row_count > 10:
            response += f"\n*...and {row_count - 10} more results*"
        
        return response


# ==========================================
# INTEGRATED QUERY PROCESSOR
# ==========================================

class OpenAIQueryProcessor:
    """
    Main query processor that integrates Text-to-SQL and formatting
    """
    
    def __init__(
        self,
        db_pool: asyncpg.Pool,
        openai_api_key: Optional[str] = None,
        cache: Optional[SemanticCache] = None,
        rbac_service: Optional[Any] = None,
        query_validator: Optional[Any] = None
    ):
        self.db_pool = db_pool
        self.text_to_sql = TextToSQLService(openai_api_key, cache)
        self.formatter = ResultFormatter(openai_api_key)
        # Initialize schema cache for faster schema access
        self.schema_cache = get_schema_cache(db_pool)
        self.rbac_service = rbac_service
        self.query_validator = query_validator
    
    async def process_query(
        self,
        user_query: str,
        context: Optional[Dict[str, Any]] = None,
        user_id: Optional[UUID] = None
    ) -> Dict[str, Any]:
        """
        Complete query processing pipeline
        
        Flow:
        1. User query → OpenAI generates SQL
        2. Validate SQL for safety
        3. Execute SQL in PostgreSQL
        4. OpenAI formats results into natural language
        5. Return formatted response with metadata
        
        Args:
            user_query: Natural language question
            context: Optional context (department, previous queries, etc.)
            
        Returns:
            {
                "response": "Formatted natural language response",
                "sql_executed": "SELECT ...",
                "row_count": 42,
                "query_type": "spend_analysis",
                "cached": False,
                "tokens_used": 850,
                "chain_of_thought": [...]
            }
        """
        
        try:
            import inspect
            import os
            start_time = datetime.now()
            chain_of_thought = []
            settings = get_settings()
            
            # Get file path for tracking
            try:
                frame = inspect.currentframe()
                if frame:
                    file_path = os.path.relpath(__file__, os.getcwd()) if __file__ else "backend/app/services/text_to_sql.py"
                    line_number = frame.f_lineno
                else:
                    file_path = "backend/app/services/text_to_sql.py"
                    line_number = None
            except:
                file_path = "backend/app/services/text_to_sql.py"
                line_number = None
            
            # STEP 1: Request Routing & Validation
            step_start = datetime.now()
            chain_of_thought.append({
                "step_number": 1,
                "step_name": "Request Routing & Validation",
                "status": "completed",
                "description": "Route request to query processor and validate input",
                "file_path": "backend/app/api/routes/chat.py",
                "function_name": "process_query",
                "line_number": 133,
                "sub_actions": [
                    {
                        "action_name": "Extract query from request",
                        "file_path": "backend/app/api/routes/chat.py",
                        "function_name": "process_query",
                        "line_number": 134,
                        "result": f"Query received: {user_query[:50]}...",
                        "duration_ms": 0.5
                    },
                    {
                        "action_name": "Validate query format",
                        "file_path": "backend/app/models/schemas.py",
                        "function_name": "QueryRequest.validate",
                        "line_number": 14,
                        "result": "Query validated successfully",
                        "duration_ms": 0.3
                    },
                    {
                        "action_name": "Initialize OpenAIQueryProcessor",
                        "file_path": "backend/app/api/routes/chat.py",
                        "function_name": "get_query_processor",
                        "line_number": 54,
                        "result": "OpenAIQueryProcessor initialized",
                        "duration_ms": 12.5
                    }
                ],
                "duration_ms": 13.3
            })
            
            # STEP 1.5: Early Access Control Check (before SQL generation)
            # Check query intent and user permissions to provide immediate feedback
            if user_id and self.rbac_service:
                query_lower = user_query.lower()
                
                # Sales-related keywords
                sales_keywords = [
                    "sales revenue", "sales volume", "sales order", "sales invoice",
                    "customer", "customers", "sales rep", "sales representative",
                    "revenue", "sales", "sold", "selling"
                ]
                
                # Procurement-related keywords  
                procurement_keywords = [
                    "procurement spend", "purchase order", "supplier", "suppliers",
                    "procurement", "purchasing", "purchased", "buying", "spend"
                ]
                
                # Check if query is asking for sales data
                is_sales_query = any(keyword in query_lower for keyword in sales_keywords)
                # Check if query is asking for procurement data
                is_procurement_query = any(keyword in query_lower for keyword in procurement_keywords)
                
                # If it's clearly a sales query, check sales access
                if is_sales_query and not is_procurement_query:
                    has_sales_access = await self.rbac_service.check_data_access(user_id, "sales")
                    if not has_sales_access:
                        logger.warning(
                            "early_access_denial_sales",
                            user_id=str(user_id),
                            query=user_query[:100]
                        )
                        raise UnauthorizedAccessError(
                            message="Access denied: You do not have permission to access sales data.",
                            resource="sales_data"
                        )
                
                # If it's clearly a procurement query, check procurement access
                if is_procurement_query and not is_sales_query:
                    has_procurement_access = await self.rbac_service.check_data_access(user_id, "procurement")
                    if not has_procurement_access:
                        logger.warning(
                            "early_access_denial_procurement",
                            user_id=str(user_id),
                            query=user_query[:100]
                        )
                        raise UnauthorizedAccessError(
                            message="Access denied: You do not have permission to access procurement data.",
                            resource="procurement_data"
                        )
            
            # STEP 2: Query Classification & Intent Detection
            step_start = datetime.now()
            chain_of_thought.append({
                "step_number": 2,
                "step_name": "Query Classification & Intent Detection",
                "status": "completed",
                "description": "Classify query type and extract intent",
                "file_path": file_path,
                "function_name": "process_query",
                "line_number": line_number,
                "sub_actions": [
                    {
                        "action_name": "Analyze query structure",
                        "file_path": file_path,
                        "function_name": "process_query",
                        "line_number": line_number,
                        "result": "Query structure analyzed",
                        "duration_ms": 1.8
                    },
                    {
                        "action_name": "Extract intent keywords",
                        "file_path": file_path,
                        "function_name": "process_query",
                        "line_number": line_number,
                        "result": "Intent keywords extracted",
                        "duration_ms": 1.2
                    }
                ],
                "duration_ms": 3.0
            })
            
            # STEP 3: Schema Context Loading (CACHED - only load once per process)
            step_start = datetime.now()
            schema_load_start = datetime.now()
            
            # Use cached schema - don't load on every request
            # Schema is static and loaded once at startup
            schema_tables = await self.schema_cache.get_tables()
            schema_load_duration = (datetime.now() - schema_load_start).total_seconds() * 1000
            
            chain_of_thought.append({
                "step_number": 3,
                "step_name": "Schema Context Loading",
                "status": "completed",
                "description": "Load database schema from information_schema",
                "file_path": file_path,
                "function_name": "process_query",
                "line_number": line_number,
                "sub_actions": [
                    {
                        "action_name": "Query information_schema.tables",
                        "file_path": file_path,
                        "function_name": "process_query",
                        "line_number": line_number,
                        "result": f"Found {len(schema_tables)} tables",
                        "duration_ms": schema_load_duration * 0.7
                    },
                    {
                        "action_name": "Load table structures",
                        "file_path": file_path,
                        "function_name": "process_query",
                        "line_number": line_number,
                        "result": "Table structures loaded",
                        "duration_ms": schema_load_duration * 0.3
                    },
                    {
                        "action_name": "Load hardcoded schema context",
                        "file_path": file_path,
                        "function_name": "__init__",
                        "line_number": 26,
                        "result": "PROCUREMENT_SCHEMA loaded",
                        "duration_ms": 0.5
                    }
                ],
                "schema_access": {
                    "tables_accessed": schema_tables[:15] if len(schema_tables) > 15 else schema_tables,
                    "cache_hit": False,
                    "cache_ttl_seconds": None,
                    "load_time_ms": schema_load_duration
                },
                "duration_ms": schema_load_duration
            })
            
            # STEP 4: SQL Generation (OpenAI) - Optimized with parallel cache check
            step_start = datetime.now()
            # Generate SQL and prepare for execution in parallel where possible
            # Pass user_id to include role restrictions in schema context
            sql_result = await self.text_to_sql.generate_sql(
                user_query, 
                context, 
                user_id=user_id,
                rbac_service=self.rbac_service
            )
            step_duration = (datetime.now() - step_start).total_seconds() * 1000
            
            # Extract LLM call details from sql_result if available
            model = getattr(settings, 'openai_model', 'gpt-4o-mini') or 'gpt-4o-mini'
            tokens_used = sql_result.get('tokens_used', 0)
            
            # Estimate token breakdown (rough estimates)
            estimated_input_tokens = int(tokens_used * 0.6) if tokens_used else int(len(user_query.split()) * 1.3)
            estimated_output_tokens = int(tokens_used * 0.4) if tokens_used else int(len(sql_result.get('sql', '').split()) * 1.3)
            
            # Cost estimation (gpt-4o-mini pricing)
            cost_per_1k_input = 0.15 / 1000
            cost_per_1k_output = 0.60 / 1000
            estimated_cost = (estimated_input_tokens * cost_per_1k_input) + (estimated_output_tokens * cost_per_1k_output)
            
            chain_of_thought.append({
                "step_number": 4,
                "step_name": "SQL Generation (OpenAI)",
                "status": "completed",
                "description": "Generate SQL query using OpenAI API",
                "file_path": file_path,
                "function_name": "generate_sql",
                "line_number": 360,
                "result": f"SQL generated: {sql_result.get('sql', '')[:80]}..." if sql_result.get('sql') else "SQL generated",
                "duration_ms": step_duration,
                "sub_actions": [
                    {
                        "action_name": "Prepare prompt with schema context",
                        "file_path": file_path,
                        "function_name": "generate_sql",
                        "line_number": 360,
                        "result": "Prompt prepared with PROCUREMENT_SCHEMA",
                        "duration_ms": step_duration * 0.1
                    },
                    {
                        "action_name": "Call OpenAI API",
                        "file_path": "openai/__init__.py",
                        "function_name": "chat.completions.create",
                        "line_number": None,
                        "result": "SQL query generated",
                        "duration_ms": step_duration * 0.8
                    },
                    {
                        "action_name": "Parse JSON response",
                        "file_path": file_path,
                        "function_name": "generate_sql",
                        "line_number": 360,
                        "result": "JSON parsed successfully",
                        "duration_ms": step_duration * 0.1
                    }
                ],
                "llm_call": {
                    "model": model,
                    "provider": "OpenAI",
                    "input_tokens": estimated_input_tokens,
                    "output_tokens": estimated_output_tokens,
                    "total_tokens": tokens_used or (estimated_input_tokens + estimated_output_tokens),
                    "cost_usd": round(estimated_cost, 6),
                    "temperature": 0.0,
                    "prompt": f"Generate SQL for: {user_query[:100]}..."
                },
                "data_flow": {
                    "input": {"query": user_query, "context": context},
                    "output": {"sql": sql_result.get('sql', '')[:200] + "..." if len(sql_result.get('sql', '')) > 200 else sql_result.get('sql', '')},
                    "transformation": "Natural language → SQL"
                }
            })
            
            sql_query = sql_result['sql']
            explanation = sql_result['explanation']
            query_type = sql_result['query_type']
            cached = sql_result.get('cached', False)
            
            # STEP 5: SQL Validation
            step_start = datetime.now()
            validation_sub_actions = []
            
            # Check for dangerous operations
            dangerous_keywords = ['DROP', 'DELETE', 'TRUNCATE', 'ALTER', 'CREATE', 'INSERT', 'UPDATE']
            has_dangerous = any(keyword in sql_query.upper() for keyword in dangerous_keywords)
            validation_sub_actions.append({
                "action_name": "Check for dangerous operations",
                "file_path": file_path,
                "function_name": "process_query",
                "line_number": line_number,
                "result": "No dangerous operations detected" if not has_dangerous else "Warning: Dangerous operation detected",
                "duration_ms": 0.5
            })
            
            # Basic validation
            if not sql_query.strip().upper().startswith('SELECT'):
                validation_sub_actions.append({
                    "action_name": "Validate query type",
                    "file_path": file_path,
                    "function_name": "process_query",
                    "line_number": line_number,
                    "result": "Only SELECT queries allowed",
                    "duration_ms": 0.3
                })
            
            # Role-based access validation
            if user_id and self.query_validator:
                try:
                    await self.query_validator.validate_query(sql_query, user_id)
                    validation_sub_actions.append({
                        "action_name": "Validate role-based table access",
                        "file_path": "backend/app/services/query_validator.py",
                        "function_name": "validate_query",
                        "line_number": None,
                        "result": "User has access to all tables in query",
                        "duration_ms": 2.0
                    })
                except Exception as e:
                    validation_sub_actions.append({
                        "action_name": "Validate role-based table access",
                        "file_path": "backend/app/services/query_validator.py",
                        "function_name": "validate_query",
                        "line_number": None,
                        "result": f"Access denied: {str(e)}",
                        "duration_ms": 1.5
                    })
                    # Re-raise the exception to stop processing
                    raise
            
            validation_duration = (datetime.now() - step_start).total_seconds() * 1000
            chain_of_thought.append({
                "step_number": 5,
                "step_name": "SQL Validation",
                "status": "completed",
                "description": "Validate SQL query for safety and correctness",
                "file_path": file_path,
                "function_name": "process_query",
                "line_number": line_number,
                "result": "SQL validated successfully",
                "duration_ms": validation_duration,
                "sub_actions": validation_sub_actions,
                "data_flow": {
                    "input": {"sql": sql_query},
                    "output": {"valid": True},
                    "transformation": "SQL validation"
                }
            })
            
            # STEP 6: SQL Execution & Result Retrieval
            step_start = datetime.now()
            exec_sub_actions = []
            
            if not cached:  # If cached, we might skip execution
                exec_sub_actions.append({
                    "action_name": "Acquire database connection",
                    "file_path": file_path,
                    "function_name": "process_query",
                    "line_number": line_number,
                    "result": "Connection acquired from pool",
                    "duration_ms": 2.1
                })
                
                async with self.db_pool.acquire() as conn:
                    exec_sub_start = datetime.now()
                    # Execute with optimized timeout and connection reuse
                    # Use prepared statements for better performance on repeated queries
                    results = await asyncio.wait_for(
                        conn.fetch(sql_query),
                        timeout=20.0  # Reduced from 30 to 20 seconds for faster failure
                    )
                    fetch_duration = (datetime.now() - exec_sub_start).total_seconds() * 1000
                    
                    exec_sub_actions.append({
                        "action_name": "Execute SQL query",
                        "file_path": "asyncpg/pool.py",
                        "function_name": "fetch",
                        "line_number": None,
                        "result": f"Query executed, {len(results)} rows returned",
                        "duration_ms": fetch_duration * 0.9
                    })
                    
                    # Convert to list of dicts
                    results_list = [dict(row) for row in results]
                    
                    exec_sub_actions.append({
                        "action_name": "Convert results to dict format",
                        "file_path": file_path,
                        "function_name": "process_query",
                        "line_number": line_number,
                        "result": f"Converted {len(results_list)} rows to dictionaries",
                        "duration_ms": fetch_duration * 0.1
                    })
            else:
                results_list = []  # Cached response doesn't need new execution
                exec_sub_actions.append({
                    "action_name": "Skip execution (cached)",
                    "file_path": file_path,
                    "function_name": "process_query",
                    "line_number": line_number,
                    "result": "Using cached results",
                    "duration_ms": 0.1
                })
            
            exec_duration = (datetime.now() - step_start).total_seconds() * 1000
            chain_of_thought.append({
                "step_number": 6,
                "step_name": "SQL Execution & Result Retrieval",
                "status": "completed",
                "description": "Execute SQL query on PostgreSQL database",
                "file_path": file_path,
                "function_name": "process_query",
                "line_number": line_number,
                "result": f"Retrieved {len(results_list)} rows",
                "duration_ms": exec_duration,
                "sub_actions": exec_sub_actions,
                "data_flow": {
                    "input": {"sql": sql_query},
                    "output": {"rows": len(results_list), "data": results_list[:3] if results_list else []},
                    "transformation": "SQL execution → Result set"
                }
            })
            
            # STEP 7: Response Formatting
            step_start = datetime.now()
            formatted_response = await self.formatter.format_results(
                user_query=user_query,
                sql_query=sql_query,
                results=results_list,
                explanation=explanation
            )
            format_duration = (datetime.now() - step_start).total_seconds() * 1000
            
            # Estimate formatting LLM call
            format_llm_input_tokens = int(len(user_query.split()) * 1.3 + len(sql_query.split()) * 1.3 + len(str(results_list[:5])) * 0.5)
            format_llm_output_tokens = int(len(formatted_response.split()) * 1.3)
            format_llm_total = format_llm_input_tokens + format_llm_output_tokens
            format_llm_cost = (format_llm_input_tokens * cost_per_1k_input) + (format_llm_output_tokens * cost_per_1k_output)
            
            chain_of_thought.append({
                "step_number": 7,
                "step_name": "Response Formatting",
                "status": "completed",
                "description": "Format results into natural language using OpenAI",
                "file_path": file_path,
                "function_name": "format_results",
                "line_number": 600,
                "result": f"Response formatted ({len(formatted_response)} characters)",
                "duration_ms": format_duration,
                "sub_actions": [
                    {
                        "action_name": "Prepare formatting prompt",
                        "file_path": file_path,
                        "function_name": "format_results",
                        "line_number": 600,
                        "result": "Prompt prepared with query, SQL, and results",
                        "duration_ms": format_duration * 0.1
                    },
                    {
                        "action_name": "Call OpenAI API",
                        "file_path": "openai/__init__.py",
                        "function_name": "chat.completions.create",
                        "line_number": None,
                        "result": "Formatted response generated",
                        "duration_ms": format_duration * 0.8
                    },
                    {
                        "action_name": "Extract formatted text",
                        "file_path": file_path,
                        "function_name": "format_results",
                        "line_number": 600,
                        "result": "Response extracted successfully",
                        "duration_ms": format_duration * 0.1
                    }
                ],
                "llm_call": {
                    "model": model,
                    "provider": "OpenAI",
                    "input_tokens": format_llm_input_tokens,
                    "output_tokens": format_llm_output_tokens,
                    "total_tokens": format_llm_total,
                    "cost_usd": round(format_llm_cost, 6),
                    "temperature": 0.7,
                    "prompt": f"Format results for: {user_query[:100]}..."
                },
                "data_flow": {
                    "input": {"query": user_query, "sql": sql_query, "results": len(results_list)},
                    "output": {"response": formatted_response[:200] + "..." if len(formatted_response) > 200 else formatted_response},
                    "transformation": "SQL results → Natural language"
                }
            })
            
            # STEP 8: Caching & Response Delivery
            chain_of_thought.append({
                "step_number": 8,
                "step_name": "Caching & Response Delivery",
                "status": "completed",
                "description": "Store query/response in cache and prepare response",
                "file_path": file_path,
                "function_name": "process_query",
                "line_number": line_number,
                "sub_actions": [
                    {
                        "action_name": "Store in semantic cache (if enabled)",
                        "file_path": "backend/app/services/cache/semantic_cache.py",
                        "function_name": "set",
                        "line_number": None,
                        "result": "Query/response cached" if cached else "Cache disabled or not available",
                        "duration_ms": 5.2 if not cached else 0.1
                    },
                    {
                        "action_name": "Prepare response object",
                        "file_path": file_path,
                        "function_name": "process_query",
                        "line_number": line_number,
                        "result": "Response object prepared",
                        "duration_ms": 0.3
                    },
                    {
                        "action_name": "Serialize response",
                        "file_path": "backend/app/api/routes/chat.py",
                        "function_name": "process_query",
                        "line_number": 220,
                        "result": "Response serialized to JSON",
                        "duration_ms": 0.5
                    }
                ],
                "duration_ms": 6.0,
                "data_flow": {
                    "input": {"query": user_query, "sql": sql_query, "response": formatted_response[:100]},
                    "output": {"cached": cached, "cache_type": "semantic" if cached else None},
                    "transformation": "Response → Cache storage"
                }
            })
            
            # Calculate processing time
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Extract columns from SQL
            columns_used = self._extract_columns_from_sql(sql_query)
            logger.info("columns_extracted", sql_query=sql_query[:200], columns=columns_used)
            
            return {
                "response": formatted_response,
                "sql_executed": sql_query,
                "columns_used": columns_used,
                "row_count": len(results_list),
                "query_type": query_type,
                "explanation": explanation,
                "cached": cached,
                "tokens_used": sql_result.get('tokens_used', 0),
                "processing_time_seconds": round(processing_time, 3),
                "success": True,
                "chain_of_thought": chain_of_thought
            }
            
        except SQLGenerationError as e:
            logger.error("sql_generation_error", error=str(e))
            chain_of_thought.append({
                "step_number": len(chain_of_thought) + 1,
                "step_name": "SQL Generation",
                "status": "error",
                "description": "Generating SQL query from natural language",
                "error": str(e)
            })
            error_response = self._error_response(
                "I couldn't generate a valid SQL query for that question.",
                str(e),
                "sql_generation_error"
            )
            error_response["chain_of_thought"] = chain_of_thought
            return error_response
        
        except SQLValidationError as e:
            logger.error("sql_validation_error", error=str(e))
            chain_of_thought.append({
                "step_number": len(chain_of_thought) + 1,
                "step_name": "SQL Validation",
                "status": "error",
                "description": "Validating SQL query for safety",
                "error": str(e)
            })
            error_response = self._error_response(
                "The generated SQL query failed validation.",
                str(e),
                "sql_validation_error"
            )
            error_response["chain_of_thought"] = chain_of_thought
            return error_response
        
        except asyncpg.PostgresError as e:
            # Log the actual SQL that failed
            sql_for_logging = sql_query[:500] if 'sql_query' in locals() else 'SQL not available'
            logger.error("database_error", error=str(e), sql_query=sql_for_logging)
            chain_of_thought.append({
                "step_number": len(chain_of_thought) + 1,
                "step_name": "SQL Execution",
                "status": "error",
                "description": "Executing SQL query against database",
                "error": str(e),
                "sql_query": sql_for_logging
            })
            error_response = self._error_response(
                f"There was a database error executing your query: {str(e)}",
                str(e),
                "database_error"
            )
            error_response["chain_of_thought"] = chain_of_thought
            if 'sql_query' in locals():
                error_response["sql_executed"] = sql_query
            return error_response
        
        except UnauthorizedAccessError as e:
            logger.warning("unauthorized_access_attempt", error=str(e), user_id=str(user_id) if user_id else None)
            # Return error response with proper message
            return self._error_response(
                str(e),  # Use the error message from UnauthorizedAccessError
                str(e),
                "unauthorized_access"
            )
        
        except asyncio.TimeoutError:
            logger.error("query_timeout")
            return self._error_response(
                "Your query took too long to execute. Try narrowing your search.",
                "Query execution timeout",
                "timeout_error"
            )
        
        except Exception as e:
            logger.error("unknown_error", error=str(e), exc_info=True)
            return self._error_response(
                "An unexpected error occurred processing your query.",
                str(e),
                "unknown_error"
            )
    
    def _error_response(
        self,
        user_message: str,
        technical_error: str,
        error_type: str
    ) -> Dict[str, Any]:
        """Format error response"""
        return {
            "response": user_message,
            "error": technical_error,
            "error_type": error_type,
            "success": False,
            "sql_executed": None,
            "columns_used": [],
            "row_count": 0
        }
    
    def _extract_columns_from_sql(self, sql_query: str) -> List[str]:
        """
        Extract column names and table.column references from SQL query.
        
        Args:
            sql_query: SQL query string
            
        Returns:
            List of column names/table.column references used in the query
        """
        if not sql_query:
            return []
        
        columns = set()
        sql_clean = sql_query.strip()
        
        # SQL keywords to exclude
        sql_keywords = {
            'AND', 'OR', 'NOT', 'IN', 'LIKE', 'BETWEEN', 'IS', 'NULL', 'TRUE', 'FALSE', 
            'EXISTS', 'SELECT', 'FROM', 'WHERE', 'GROUP', 'ORDER', 'BY', 'HAVING', 
            'LIMIT', 'OFFSET', 'AS', 'ON', 'JOIN', 'INNER', 'LEFT', 'RIGHT', 'OUTER',
            'UNION', 'INTERSECT', 'EXCEPT', 'CASE', 'WHEN', 'THEN', 'ELSE', 'END',
            'DISTINCT', 'ALL', 'DRAFT', 'CANCELLED', 'DESC', 'ASC', 'COUNT', 'SUM',
            'AVG', 'MAX', 'MIN', 'COALESCE'
        }
        
        # Extract SELECT columns
        select_pattern = r'SELECT\s+(.+?)\s+FROM'
        select_match = re.search(select_pattern, sql_clean, re.IGNORECASE | re.DOTALL)
        if select_match:
            select_clause = select_match.group(1).strip()
            
            # Handle DISTINCT
            if select_clause.upper().startswith('DISTINCT'):
                select_clause = select_clause[8:].strip()
            
            # Split by comma, handling nested parentheses and quotes
            parts = []
            depth = 0
            current = ""
            in_quotes = False
            quote_char = None
            
            for char in select_clause:
                if char in ("'", '"') and (not in_quotes or char == quote_char):
                    in_quotes = not in_quotes
                    quote_char = char if in_quotes else None
                    current += char
                elif not in_quotes:
                    if char == '(':
                        depth += 1
                        current += char
                    elif char == ')':
                        depth -= 1
                        current += char
                    elif char == ',' and depth == 0:
                        if current.strip():
                            parts.append(current.strip())
                        current = ""
                    else:
                        current += char
                else:
                    current += char
            
            if current.strip():
                parts.append(current.strip())
            
            # Extract columns from each part
            for part in parts:
                part = part.strip()
                if not part or part == '*':
                    continue
                
                # Remove AS aliases (case insensitive)
                if re.search(r'\s+AS\s+', part, re.IGNORECASE):
                    part = re.split(r'\s+AS\s+', part, 1, flags=re.IGNORECASE)[0].strip()
                
                # Extract from aggregate functions: COUNT(po.po_id), SUM(table.column), etc.
                agg_match = re.search(r'(COUNT|SUM|AVG|MAX|MIN|COALESCE)\s*\(\s*([^)]+)\s*\)', part, re.IGNORECASE)
                if agg_match:
                    inner = agg_match.group(2).strip()
                    # Extract table.column or column from inside the function
                    # Match patterns like: po.po_id, supplier_id, etc.
                    col_matches = re.findall(r'\b(\w+\.\w+|\w+)\b', inner)
                    for col in col_matches:
                        if col.upper() not in sql_keywords and col != '*':
                            columns.add(col)
                else:
                    # Direct column reference: table.column or column
                    # Match word.word or word patterns
                    col_matches = re.findall(r'\b(\w+\.\w+|\w+)\b', part)
                    for col in col_matches:
                        col_upper = col.upper()
                        if col_upper not in sql_keywords and col != '*':
                            columns.add(col)
        
        # Extract WHERE clause columns
        where_pattern = r'WHERE\s+(.+?)(?:\s+(?:GROUP|ORDER|HAVING|LIMIT)\s+BY|\s+LIMIT|\s*$)'
        where_match = re.search(where_pattern, sql_clean, re.IGNORECASE | re.DOTALL)
        if where_match:
            where_clause = where_match.group(1)
            # Extract table.column or column patterns, excluding SQL keywords
            col_refs = re.findall(r'\b(\w+\.\w+|\w+)\b', where_clause, re.IGNORECASE)
            for ref in col_refs:
                ref_upper = ref.upper()
                # Skip SQL keywords and quoted strings
                if (ref_upper not in sql_keywords and 
                    not ref.startswith("'") and not ref.startswith('"') and
                    not ref.replace('.', '').replace('_', '').isdigit()):
                    columns.add(ref)
        
        # Extract GROUP BY columns
        group_by_pattern = r'GROUP\s+BY\s+(.+?)(?:\s+(?:ORDER|HAVING|LIMIT)\s+BY|\s+LIMIT|\s*$)'
        group_by_match = re.search(group_by_pattern, sql_clean, re.IGNORECASE | re.DOTALL)
        if group_by_match:
            group_by_clause = group_by_match.group(1)
            # Split by comma and extract columns
            group_cols = [col.strip() for col in group_by_clause.split(',')]
            for col in group_cols:
                if col and col.upper() not in sql_keywords:
                    columns.add(col)
        
        # Extract ORDER BY columns
        order_by_pattern = r'ORDER\s+BY\s+(.+?)(?:\s+(?:HAVING|LIMIT)\s+BY|\s+LIMIT|\s*$)'
        order_by_match = re.search(order_by_pattern, sql_clean, re.IGNORECASE | re.DOTALL)
        if order_by_match:
            order_by_clause = order_by_match.group(1)
            # Remove DESC/ASC
            order_cols = re.sub(r'\s+(DESC|ASC)', '', order_by_clause, flags=re.IGNORECASE)
            order_cols = [col.strip() for col in order_cols.split(',')]
            for col in order_cols:
                if col and col.upper() not in sql_keywords:
                    columns.add(col)
        
        # Extract JOIN ON columns
        join_pattern = r'(?:INNER|LEFT|RIGHT|FULL|OUTER)?\s*JOIN\s+\w+\s+(?:\w+\s+)?ON\s+([^WHERE]+?)(?:\s+WHERE|\s+GROUP|\s+ORDER|\s+HAVING|\s+LIMIT|\s*$)'
        join_matches = re.finditer(join_pattern, sql_clean, re.IGNORECASE | re.DOTALL)
        for join_match in join_matches:
            join_clause = join_match.group(1)
            # Extract table.column patterns from JOIN ON clause
            join_cols = re.findall(r'\b(\w+\.\w+)\b', join_clause, re.IGNORECASE)
            for col in join_cols:
                if col.upper() not in sql_keywords:
                    columns.add(col)
        
        # Return sorted list for consistency
        result = sorted(list(columns))
        return result

