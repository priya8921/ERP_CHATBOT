"""
Updated Chat Endpoint - Replaces Hardcoded Logic

Uses OpenAI Text-to-SQL for intelligent query processing.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
import asyncio
from typing import Optional

import asyncpg
from datetime import datetime
import structlog

from app.models.schemas import (
    QueryRequest,
    QueryResponse,
    ValidationResponse,
    QueryExamplesResponse,
    FeedbackRequest
)
from app.services.text_to_sql import OpenAIQueryProcessor
from app.services.vanna_processor import VANNA_AVAILABLE, VannaQueryProcessor
from app.services.cache.semantic_cache import SemanticCache
from app.core.cache_config import CacheConfig
from app.core.config import get_settings
from app.core.ids import normalize_user_id
from app.core.exceptions import SQLGenerationError, SQLValidationError, UnauthorizedAccessError
from app.core.metrics import (
    query_duration,
    query_throughput as query_total,
    cache_hits as cache_hits_total,
    llm_tokens_used as llm_tokens_total
)
from app.api.middleware.permissions import require_permission

logger = structlog.get_logger(__name__)


router = APIRouter(prefix="/api/chat", tags=["chat"])

# ==========================================
# DEPENDENCIES
# ==========================================
# Processors are expensive to build (OpenAI clients, Vanna + ChromaDB), so each is
# created once per process and kept on app.state. Routes list the auth dependency
# first so unauthenticated requests are rejected before any of this runs.

_processor_lock = asyncio.Lock()


async def get_db_pool(request: Request) -> asyncpg.Pool:
    """Get database connection pool from app state"""
    pool = getattr(request.app.state, "db_pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail="Database connection pool not available")
    return pool


def _semantic_cache(request: Request) -> Optional[SemanticCache]:
    redis_client = getattr(request.app.state, "redis", None)
    if redis_client is None:
        return None
    cache_config = CacheConfig()
    return SemanticCache(
        redis_client=redis_client,
        similarity_threshold=cache_config.semantic_similarity_threshold,
        default_ttl=cache_config.get_ttl_map().get("sql", 1800),
        index_name=cache_config.semantic_cache_index_name,
    )


async def get_query_processor(
    request: Request,
    db_pool: asyncpg.Pool = Depends(get_db_pool),
) -> OpenAIQueryProcessor:
    """Shared OpenAI text-to-SQL processor (also the fallback for Vanna)."""
    processor = getattr(request.app.state, "query_processor", None)
    if processor is not None:
        return processor

    settings = get_settings()
    if not settings.openai_api_key:
        raise HTTPException(
            status_code=503,
            detail="OpenAI API key not configured. Please set OPENAI_API_KEY in environment variables."
        )

    async with _processor_lock:
        processor = getattr(request.app.state, "query_processor", None)
        if processor is None:
            processor = OpenAIQueryProcessor(
                db_pool=db_pool,
                openai_api_key=settings.openai_api_key,
                cache=_semantic_cache(request),
                rbac_service=getattr(request.app.state, "rbac_service", None),
                query_validator=getattr(request.app.state, "query_validator", None),
            )
            request.app.state.query_processor = processor
            logger.info("query_processor_initialized")
    return processor


async def get_vanna_processor(
    request: Request,
    db_pool: asyncpg.Pool = Depends(get_db_pool),
) -> Optional[VannaQueryProcessor]:
    """Shared Vanna processor, or None if Vanna is unavailable (falls back to OpenAI)."""
    state = request.app.state
    if getattr(state, "vanna_init_done", False):
        return getattr(state, "vanna_processor", None)

    settings = get_settings()
    async with _processor_lock:
        if getattr(state, "vanna_init_done", False):
            return getattr(state, "vanna_processor", None)

        processor = None
        if not settings.openai_api_key:
            logger.warning("openai_api_key_not_set", message="Vanna processor requires OpenAI API key")
        elif not VANNA_AVAILABLE:
            logger.warning("vanna_not_available", message="Install: pip install vanna chromadb")
        else:
            try:
                processor = await asyncio.to_thread(
                    VannaQueryProcessor,
                    db_pool=db_pool,
                    db_uri=settings.resolved_database_url,
                    chromadb_path=settings.vanna_chromadb_path,
                    rbac_service=getattr(state, "rbac_service", None),
                    query_validator=getattr(state, "query_validator", None),
                )
                logger.info("vanna_processor_initialized")
            except Exception as e:
                logger.error("vanna_processor_initialization_failed", error=str(e), exc_info=True)

        state.vanna_processor = processor
        state.vanna_init_done = True
    return processor

# ==========================================
# MAIN QUERY ENDPOINT
# ==========================================

@router.post("/query", response_model=QueryResponse)
async def process_query(
    request: QueryRequest,
    http_request: Request,
    user: dict = Depends(require_permission("query_data")),
    processor: OpenAIQueryProcessor = Depends(get_query_processor),
    vanna_processor: Optional[VannaQueryProcessor] = Depends(get_vanna_processor),
):
    """
    Process natural language query using Vanna (simplified - 1 LLM call).
    
    NEW FLOW (with Vanna):
    1. SQL Generation + Response Formatting (single Vanna call)
    2. SQL Validation
    3. SQL Execution
    4. Return formatted response
    
    Falls back to OpenAIQueryProcessor if Vanna unavailable.
    """
    
    # Get correlation ID from request state
    correlation_id = getattr(http_request.state, 'correlation_id', None)
    
    logger.info(
        "processing_query",
        correlation_id=correlation_id,
        query=request.query[:100],
        query_length=len(request.query),
        using_vanna=vanna_processor is not None
    )
    
    start_time = datetime.now()
    
    try:
        # Build context from request
        context = {
            "department": request.context.get("department") if request.context else None,
            "business_unit": request.context.get("business_unit") if request.context else None,
            "previous_queries": request.context.get("previous_queries", []) if request.context else []
        }
        
        # Extract user_id from user dict
        user_id = normalize_user_id(user.get("user_id")) if user else None
        
        # Try Vanna processor first (if available) - simplified 1 LLM call
        if vanna_processor:
            try:
                result = await vanna_processor.process_query(
                    query=request.query,
                    context=context,
                    user_id=user_id
                )
                # If Vanna failed but returned a result, check if we should fallback
                if not result.get('success', False):
                    logger.warning("vanna_failed_fallback", query=request.query[:100])
                    # Fallback to OpenAIQueryProcessor
                    result = await processor.process_query(
                        user_query=request.query,
                        context=context,
                        user_id=user_id
                    )
            except UnauthorizedAccessError as e:
                # Access denied - don't fallback, return error immediately
                logger.warning("unauthorized_access_attempt", error=str(e), query=request.query[:100], user_id=str(user_id) if user_id else None)
                raise HTTPException(
                    status_code=403,
                    detail={
                        "message": str(e),
                        "error_type": "unauthorized_access",
                        "correlation_id": correlation_id
                    }
                )
            except (SQLGenerationError, SQLValidationError) as e:
                # Vanna couldn't generate/validate SQL - fallback to OpenAIQueryProcessor
                logger.warning("vanna_error_fallback", error=str(e), query=request.query[:100])
                result = await processor.process_query(
                    user_query=request.query,
                    context=context,
                    user_id=user_id
                )
            except Exception as e:
                # Other Vanna errors - fallback to OpenAIQueryProcessor
                logger.warning("vanna_exception_fallback", error=str(e), query=request.query[:100])
                result = await processor.process_query(
                    user_query=request.query,
                    context=context,
                    user_id=user_id
                )
        else:
            # Fallback to OpenAIQueryProcessor
            result = await processor.process_query(
                user_query=request.query,
                context=context,
                user_id=user_id
            )
        
        # Calculate duration
        duration = (datetime.now() - start_time).total_seconds()
        
        # Record metrics
        query_total.labels(
            query_type=result.get('query_type', 'unknown'),
            status='success' if result['success'] else 'error'
        ).inc()
        
        query_duration.labels(
            query_type=result.get('query_type', 'unknown')
        ).observe(duration)
        
        if result.get('cached'):
            cache_hits_total.labels(cache_type='semantic').inc()
        
        if result.get('tokens_used'):
            llm_tokens_total.labels(
                provider='openai',
                model=result.get('model', 'gpt-4o'),
                type='total'
            ).inc(result['tokens_used'])
        
        # Log result
        logger.info(
            "query_processed_successfully",
            correlation_id=correlation_id,
            query_type=result.get('query_type'),
            row_count=result.get('row_count', 0),
            cached=result.get('cached', False),
            duration_seconds=duration,
            tokens_used=result.get('tokens_used', 0)
        )
        
        # Return response
        if result['success']:
            return QueryResponse(
                response=result['response'],
                query_type=result.get('query_type', 'general'),
                sql_executed=result.get('sql_executed'),
                row_count=result.get('row_count', 0),
                explanation=result.get('explanation'),
                cached=result.get('cached', False),
                duration_seconds=duration,
                correlation_id=correlation_id,
                tokens_used=result.get('tokens_used', 0),
                error=None, # Explicitly set error to None on success
                chain_of_thought=result.get('chain_of_thought')
            )
        else:
            # Error occurred
            logger.error(
                "query_processing_failed",
                correlation_id=correlation_id,
                error_type=result.get('error_type'),
                error=result.get('error')
            )
            
            # Return error response in consistent format
            error_detail = result.get('error', result.get('response', 'Query processing failed'))
            raise HTTPException(
                status_code=400,
                detail={
                    "message": result.get('response', error_detail),
                    "error_type": result.get('error_type', 'query_processing_error'),
                    "error_details": error_detail,
                    "correlation_id": correlation_id
                }
            )
    
    except UnauthorizedAccessError as e:
        # Access denied - return proper error message
        duration = (datetime.now() - start_time).total_seconds()
        logger.warning(
            "unauthorized_access_attempt",
            correlation_id=correlation_id,
            error=str(e),
            query=request.query[:100]
        )
        
        query_total.labels(
            query_type='unauthorized',
            status='error'
        ).inc()
        
        raise HTTPException(
            status_code=403,
            detail={
                "message": str(e),
                "error_type": "unauthorized_access",
                "correlation_id": correlation_id
            }
        )
    
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    
    except Exception as e:
        # Unexpected error
        duration = (datetime.now() - start_time).total_seconds()
        
        logger.error(
            "unexpected_error_processing_query",
            correlation_id=correlation_id,
            error=str(e),
            error_type=type(e).__name__,
            exc_info=True
        )
        
        query_total.labels(query_type='unknown', status='error').inc()
        
        error_message = "An unexpected error occurred processing your query. Please try again."
        
        raise HTTPException(
            status_code=500,
            detail={
                "message": error_message,
                "error_type": type(e).__name__,
                "correlation_id": correlation_id
            }
        )

# ==========================================
# QUERY EXAMPLES ENDPOINT
# ==========================================

@router.get("/examples", response_model=QueryExamplesResponse)
async def get_query_examples():
    """
    Return example queries users can try
    
    Helps with discoverability
    """
    
    examples = {
        "spend_analysis": [
            "What's our total procurement spend this year?",
            "Show me spending by category for Q1 2024",
            "Compare our spend between this quarter and last quarter",
            "What's our average order value by department?"
        ],
        "supplier_performance": [
            "Which suppliers have the best ratings?",
            "Show me suppliers with ratings below 3.0",
            "What are the top 10 suppliers by order volume?",
            "Which suppliers are in the USA?"
        ],
        "contract_management": [
            "Which contracts are expiring in the next 90 days?",
            "Show me all active contracts over $1M",
            "What's our total contract value?",
            "List contracts that expired last quarter"
        ],
        "invoice_analysis": [
            "How many invoices are pending payment?",
            "Show me overdue invoices",
            "What's our average invoice amount?",
            "Which invoices are disputed?"
        ],
        "order_tracking": [
            "Show me open purchase orders",
            "What's the status of recent orders?",
            "List orders from suppliers",
            "Show me orders over $50,000 this month"
        ],
        "product_analysis": [
            "List products with price greater than $100",
            "Show me products by category",
            "What are the most expensive products?",
            "Which products are inactive?"
        ]
    }
    
    return {
        "examples": examples,
        "tips": [
            "Be specific with dates (e.g., 'this year', 'Q1 2024', 'last 3 months')",
            "Use exact supplier names when possible",
            "You can ask for comparisons, trends, and rankings",
            "Results are typically limited to 100 rows for performance"
        ]
    }

# ==========================================
# QUERY VALIDATION ENDPOINT
# ==========================================

@router.post("/validate", response_model=ValidationResponse)
async def validate_query(
    request: QueryRequest,
    user: dict = Depends(require_permission("query_data")),
    processor: OpenAIQueryProcessor = Depends(get_query_processor),
):
    """
    Validate a query without executing it
    
    Useful for query builders or previews
    """
    
    try:
        # Generate SQL but don't execute
        sql_result = await processor.text_to_sql.generate_sql(
            user_query=request.query,
            context=request.context,
            user_id=normalize_user_id(user.get("user_id")),
            rbac_service=processor.rbac_service,
        )
        
        return ValidationResponse(
            valid=True,
            sql=sql_result['sql'],
            explanation=sql_result['explanation'],
            query_type=sql_result['query_type'],
            estimated_rows=str(sql_result.get('estimated_rows', 'Unknown'))
        )
    
    except Exception as e:
        logger.error("query_validation_error", error=str(e), exc_info=True)
        message = e.message if isinstance(e, (SQLGenerationError, SQLValidationError)) else "Query validation failed"
        return ValidationResponse(
            valid=False,
            error=message,
            error_type=type(e).__name__
        )

# ==========================================
# QUERY HISTORY ENDPOINT (Optional)
# ==========================================

@router.get("/history")
async def get_query_history(
    limit: int = 10,
    user_id: Optional[str] = None,
    user: dict = Depends(require_permission("query_data"))
):
    """
    Get recent query history
    
    Useful for "ask similar question" feature
    
    TODO: Implement with actual storage (Redis/PostgreSQL)
    """
    from app.models.schemas import QueryHistoryResponse
    
    # Placeholder - implement with actual storage
    return QueryHistoryResponse(
        history=[],
        total_count=0,
        page=1,
        page_size=limit
    )

# ==========================================
# FEEDBACK ENDPOINT
# ==========================================

@router.post("/feedback")
async def submit_feedback(
    feedback: FeedbackRequest,
    user: dict = Depends(require_permission("query_data"))
):
    """
    Submit feedback on query results
    
    Used to improve the system over time
    """
    
    logger.info(
        "feedback_received",
        query=feedback.query[:100],
        helpful=feedback.helpful,
        rating=feedback.rating,
        feedback=feedback.feedback_text
    )
    
    # TODO: Store feedback in database for analysis
    
    return {
        "message": "Thank you for your feedback!",
        "recorded": True,
        "query": feedback.query[:100],
        "helpful": feedback.helpful,
        "rating": feedback.rating
    }
