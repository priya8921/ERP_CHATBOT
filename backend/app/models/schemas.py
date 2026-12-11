"""
Updated Pydantic Schemas for OpenAI Integration

Comprehensive schemas for all API endpoints.
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
from datetime import datetime

# ==========================================
# REQUEST MODELS
# ==========================================

class QueryRequest(BaseModel):
    """Request model for query endpoint"""
    
    query: str = Field(
        ...,
        description="Natural language query",
        min_length=1,
        max_length=1000,
        example="What's our total procurement spend this year?"
    )
    
    context: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Optional context (department, previous queries, etc.)",
        example={
            "department": "IT",
            "business_unit": "North America",
            "previous_queries": ["Show me suppliers", "What's our spend?"]
        }
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "Show me top 5 suppliers by order volume",
                "context": {
                    "department": "Operations"
                }
            }
        }

# ==========================================
# RESPONSE MODELS
# ==========================================

class SubAction(BaseModel):
    """Sub-action within a workflow step"""
    action_name: str = Field(..., description="Name of the sub-action")
    file_path: Optional[str] = Field(default=None, description="File path where action occurs")
    function_name: Optional[str] = Field(default=None, description="Function name")
    line_number: Optional[int] = Field(default=None, description="Line number")
    result: Optional[str] = Field(default=None, description="Result/output")
    duration_ms: Optional[float] = Field(default=None, description="Duration in milliseconds")

class LLMCallDetails(BaseModel):
    """Details about an LLM API call"""
    model: Optional[str] = Field(default=None, description="Model used (e.g., gpt-4o-mini)")
    provider: Optional[str] = Field(default=None, description="Provider (e.g., OpenAI)")
    input_tokens: Optional[int] = Field(default=None, description="Input tokens")
    output_tokens: Optional[int] = Field(default=None, description="Output tokens")
    total_tokens: Optional[int] = Field(default=None, description="Total tokens")
    cost_usd: Optional[float] = Field(default=None, description="Cost in USD")
    temperature: Optional[float] = Field(default=None, description="Temperature setting")
    prompt: Optional[str] = Field(default=None, description="Prompt sent (truncated)")

class SchemaAccessDetails(BaseModel):
    """Details about schema access"""
    tables_accessed: Optional[List[str]] = Field(default=None, description="Tables accessed")
    columns_accessed: Optional[Dict[str, List[str]]] = Field(default=None, description="Columns per table")
    cache_hit: Optional[bool] = Field(default=None, description="Whether schema was cached")
    cache_ttl_seconds: Optional[int] = Field(default=None, description="Cache TTL")
    load_time_ms: Optional[float] = Field(default=None, description="Schema load time")

class DataFlow(BaseModel):
    """Data flow information"""
    input: Optional[Dict[str, Any]] = Field(default=None, description="Input data")
    output: Optional[Dict[str, Any]] = Field(default=None, description="Output data")
    transformation: Optional[str] = Field(default=None, description="Transformation applied")

class ChainOfThoughtStep(BaseModel):
    """Single step in chain of thought with detailed workflow information"""
    step_number: int = Field(..., description="Step number (1, 2, 3...)")
    step_name: str = Field(..., description="Name of the step")
    status: str = Field(..., description="Status: 'pending', 'processing', 'completed', 'error'")
    description: str = Field(..., description="What this step does")
    result: Optional[str] = Field(default=None, description="Result or output of this step")
    duration_ms: Optional[float] = Field(default=None, description="Duration in milliseconds")
    error: Optional[str] = Field(default=None, description="Error message if failed")
    
    # Enhanced workflow details
    file_path: Optional[str] = Field(default=None, description="File path where step occurs")
    function_name: Optional[str] = Field(default=None, description="Function name")
    line_number: Optional[int] = Field(default=None, description="Line number")
    sub_actions: Optional[List[SubAction]] = Field(default=None, description="Sub-actions within this step")
    llm_call: Optional[LLMCallDetails] = Field(default=None, description="LLM call details if applicable")
    schema_access: Optional[SchemaAccessDetails] = Field(default=None, description="Schema access details")
    data_flow: Optional[DataFlow] = Field(default=None, description="Data flow information")

class QueryResponse(BaseModel):
    """Response model for query endpoint"""
    
    response: str = Field(
        ...,
        description="Formatted natural language response"
    )
    
    query_type: str = Field(
        default="general",
        description="Type of query processed",
        example="spend_analysis"
    )
    
    sql_executed: Optional[str] = Field(
        default=None,
        description="SQL query that was executed (for transparency)",
        example="SELECT SUM(total_amount) FROM purchase_orders WHERE..."
    )
    
    row_count: int = Field(
        default=0,
        description="Number of rows returned by query",
        ge=0
    )
    
    explanation: Optional[str] = Field(
        default=None,
        description="Explanation of what the query does",
        example="This query calculates total spend by joining suppliers with purchase orders"
    )
    
    cached: bool = Field(
        default=False,
        description="Whether this response came from cache"
    )
    
    duration_seconds: Optional[float] = Field(
        default=None,
        description="Query processing time in seconds",
        ge=0
    )
    
    correlation_id: Optional[str] = Field(
        default=None,
        description="Unique ID for tracing this request"
    )
    
    tokens_used: int = Field(
        default=0,
        description="Number of OpenAI tokens used",
        ge=0
    )
    
    error: Optional[str] = Field(
        default=None,
        description="Error message if query failed"
    )
    
    chain_of_thought: Optional[List[ChainOfThoughtStep]] = Field(
        default=None,
        description="Step-by-step processing chain for transparency"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "response": "Your total procurement spend for 2024 is $12,450,000 across 1,245 orders...",
                "query_type": "spend_analysis",
                "sql_executed": "SELECT SUM(total_amount) as total FROM purchase_orders WHERE...",
                "row_count": 1,
                "explanation": "Calculates total spend for current year",
                "cached": False,
                "duration_seconds": 2.45,
                "correlation_id": "abc123",
                "tokens_used": 850
            }
        }

# ==========================================
# VALIDATION RESPONSE
# ==========================================

class ValidationResponse(BaseModel):
    """Response model for query validation endpoint"""
    
    valid: bool = Field(
        ...,
        description="Whether the query is valid"
    )
    
    sql: Optional[str] = Field(
        default=None,
        description="Generated SQL if valid"
    )
    
    explanation: Optional[str] = Field(
        default=None,
        description="Explanation of the query"
    )
    
    query_type: Optional[str] = Field(
        default=None,
        description="Classified query type"
    )
    
    estimated_rows: Optional[str] = Field(
        default=None,
        description="Estimated number of rows"
    )
    
    error: Optional[str] = Field(
        default=None,
        description="Error message if invalid"
    )
    
    error_type: Optional[str] = Field(
        default=None,
        description="Type of error"
    )

# ==========================================
# EXAMPLES RESPONSE
# ==========================================

class QueryExamplesResponse(BaseModel):
    """Response model for examples endpoint"""
    
    examples: Dict[str, List[str]] = Field(
        ...,
        description="Example queries by category"
    )
    
    tips: List[str] = Field(
        ...,
        description="Tips for writing better queries"
    )

# ==========================================
# FEEDBACK REQUEST
# ==========================================

class FeedbackRequest(BaseModel):
    """Request model for feedback endpoint"""
    
    query: str = Field(
        ...,
        description="Original query"
    )
    
    response: str = Field(
        ...,
        description="Response that was given"
    )
    
    helpful: bool = Field(
        ...,
        description="Was the response helpful?"
    )
    
    feedback_text: Optional[str] = Field(
        default=None,
        description="Additional feedback text",
        max_length=1000
    )
    
    rating: Optional[int] = Field(
        default=None,
        description="Rating 1-5",
        ge=1,
        le=5
    )

# ==========================================
# METRICS RESPONSE
# ==========================================

class LLMCostMetrics(BaseModel):
    """Response model for LLM cost metrics"""
    
    daily_tokens: Dict[str, Any] = Field(
        ...,
        description="Total tokens used today by model"
    )
    
    daily_cost: float = Field(
        ...,
        description="Estimated cost for today in USD",
        ge=0.0
    )
    
    monthly_estimate: float = Field(
        ...,
        description="Estimated monthly cost in USD",
        ge=0.0
    )
    
    cache_hit_rate: float = Field(
        ...,
        description="Cache hit rate (0.0 to 1.0)",
        ge=0.0,
        le=1.0
    )
    
    cost_savings: float = Field(
        ...,
        description="Cost savings from caching in USD",
        ge=0.0
    )
    
    queries_today: Optional[int] = Field(
        default=None,
        description="Number of queries processed today",
        ge=0
    )
    
    avg_tokens_per_query: Optional[float] = Field(
        default=None,
        description="Average tokens per query",
        ge=0.0
    )

# ==========================================
# HEALTH CHECK RESPONSE
# ==========================================

class HealthCheckResponse(BaseModel):
    """Response model for health check"""
    
    status: str = Field(
        ...,
        description="Overall health status",
        example="healthy"
    )
    
    components: Dict[str, Dict[str, Any]] = Field(
        ...,
        description="Status of individual components"
    )
    
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Health check timestamp"
    )
    
    version: str = Field(
        default="2.0.0",
        description="API version"
    )

# ==========================================
# ERROR RESPONSE
# ==========================================

class ErrorResponse(BaseModel):
    """Standard error response"""
    
    message: str = Field(
        ...,
        description="User-friendly error message"
    )
    
    error_type: str = Field(
        ...,
        description="Type of error",
        example="sql_generation_error"
    )
    
    error_details: Optional[str] = Field(
        default=None,
        description="Technical error details"
    )
    
    correlation_id: Optional[str] = Field(
        default=None,
        description="Request correlation ID for debugging"
    )
    
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Error timestamp"
    )

# ==========================================
# STREAMING RESPONSE (for WebSocket)
# ==========================================

class StreamChunk(BaseModel):
    """Individual chunk in streaming response"""
    
    type: str = Field(
        ...,
        description="Chunk type: 'progress', 'data', 'error', 'complete'",
        example="data"
    )
    
    content: Any = Field(
        ...,
        description="Chunk content"
    )
    
    progress: Optional[float] = Field(
        default=None,
        description="Progress percentage (0.0 to 1.0)",
        ge=0.0,
        le=1.0
    )
    
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Chunk timestamp"
    )

# ==========================================
# CACHE STATISTICS
# ==========================================

class CacheStatistics(BaseModel):
    """Cache performance statistics"""
    
    total_queries: int = Field(
        ...,
        description="Total queries processed",
        ge=0
    )
    
    cache_hits: int = Field(
        ...,
        description="Number of cache hits",
        ge=0
    )
    
    cache_misses: int = Field(
        ...,
        description="Number of cache misses",
        ge=0
    )
    
    hit_rate: float = Field(
        ...,
        description="Cache hit rate (0.0 to 1.0)",
        ge=0.0,
        le=1.0
    )
    
    avg_similarity_score: Optional[float] = Field(
        default=None,
        description="Average similarity score for cache hits",
        ge=0.0,
        le=1.0
    )
    
    cache_size: int = Field(
        ...,
        description="Number of items in cache",
        ge=0
    )
    
    evictions: int = Field(
        default=0,
        description="Number of cache evictions",
        ge=0
    )

# ==========================================
# QUERY HISTORY
# ==========================================

class QueryHistoryItem(BaseModel):
    """Single item in query history"""
    
    query: str = Field(..., description="User query")
    response: str = Field(..., description="System response")
    query_type: str = Field(..., description="Type of query")
    timestamp: datetime = Field(..., description="When query was executed")
    cached: bool = Field(default=False, description="Whether response was cached")
    duration_seconds: float = Field(..., description="Processing duration", ge=0.0)
    tokens_used: int = Field(default=0, description="Tokens used", ge=0)


class QueryHistoryResponse(BaseModel):
    """Response for query history endpoint"""
    
    history: List[QueryHistoryItem] = Field(
        ...,
        description="List of recent queries"
    )
    
    total_count: int = Field(
        ...,
        description="Total number of queries in history",
        ge=0
    )
    
    page: int = Field(
        default=1,
        description="Current page number",
        ge=1
    )
    
    page_size: int = Field(
        default=10,
        description="Items per page",
        ge=1,
        le=100
    )
