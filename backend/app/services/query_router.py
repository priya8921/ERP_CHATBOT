"""
Query processing pipeline with integrated caching, error handling, metrics, and streaming.
"""
from typing import Optional, Dict, Any, List, AsyncGenerator
import time
import uuid
import structlog

from app.core.exceptions import (
    ValidationError,
    MalformedQueryError,
)
from app.core.metrics import MetricsCollector, track_performance
from app.core.logging_config import set_correlation_id, get_correlation_id
from app.services.cache import CacheManager
from app.services.llm_service import LLMService
from app.services.streaming.sql_streamer import SQLStreamer
from app.services.error_recovery import ErrorRecovery
from app.utils.logger import log_performance, log_error_with_context

logger = structlog.get_logger(__name__)


class QueryRouter:
    """
    Routes queries to appropriate handlers with integrated features.
    """
    
    def __init__(
        self,
        llm_service: LLMService,
        cache_manager: Optional[CacheManager] = None,
        sql_streamer: Optional[SQLStreamer] = None,
        error_recovery: Optional[ErrorRecovery] = None
    ):
        """
        Initialize query router.
        
        Args:
            llm_service: LLM service instance
            cache_manager: Cache manager instance
            sql_streamer: SQL streamer instance
            error_recovery: Error recovery instance
        """
        self.llm_service = llm_service
        self.cache_manager = cache_manager
        self.sql_streamer = sql_streamer
        self.error_recovery = error_recovery or ErrorRecovery()
    
    @track_performance(query_type="general")
    async def process_query(
        self,
        user_query: str,
        context: Optional[Dict[str, Any]] = None,
        correlation_id: Optional[str] = None,
        use_cache: bool = True,
        enable_streaming: bool = False
    ) -> Dict[str, Any]:
        """
        Process user query with full pipeline integration.
        
        Args:
            user_query: User's query text
            context: Optional context dictionary
            correlation_id: Optional correlation ID for tracing
            use_cache: Whether to use cache
            enable_streaming: Whether to enable streaming for long operations
            
        Returns:
            Dictionary with response and metadata
        """
        # Set correlation ID
        if not correlation_id:
            correlation_id = str(uuid.uuid4())
        set_correlation_id(correlation_id)
        
        start_time = time.time()
        query_type = "general"
        status = "success"
        
        try:
            # Step 1: Validate query
            self._validate_query(user_query)
            
            # Step 2: Classify query type
            query_type = await self._classify_query(user_query)
            
            # Step 3: Process query based on type
            if enable_streaming and query_type in ("sql", "forecast"):
                # Use streaming for long operations
                return {
                    "type": "streaming",
                    "correlation_id": correlation_id,
                    "message": "Streaming enabled - use WebSocket endpoint"
                }
            else:
                # Standard processing
                response = await self._process_query_standard(
                    user_query=user_query,
                    query_type=query_type,
                    context=context,
                    correlation_id=correlation_id,
                    use_cache=use_cache
                )
                
                duration = time.time() - start_time
                MetricsCollector.record_query(query_type, duration, status)
                
                return {
                    "response": response,
                    "query_type": query_type,
                    "correlation_id": correlation_id,
                    "duration_seconds": round(duration, 3),
                    "cached": response.get("cached", False) if isinstance(response, dict) else False
                }
        
        except Exception as e:
            duration = time.time() - start_time
            status = "error"
            MetricsCollector.record_query(query_type, duration, status)
            
            log_error_with_context(e, {"query": user_query[:100], "query_type": query_type})
            
            # Use error recovery if available
            if self.error_recovery:
                try:
                    # Try cached fallback
                    if self.cache_manager:
                        cached_result = await self.error_recovery.with_cached_fallback(
                            lambda: self._process_query_standard(
                                user_query, query_type, context, correlation_id, False
                            ),
                            lambda: self._get_cached_response(user_query, context),
                            user_query,
                            query_type,
                            context,
                            correlation_id,
                            False
                        )
                        return {
                            "response": cached_result,
                            "query_type": query_type,
                            "correlation_id": correlation_id,
                            "duration_seconds": round(duration, 3),
                            "cached": True,
                            "degraded": True
                        }
                except Exception as recovery_error:
                    logger.error("error_recovery_failed", error=str(recovery_error))
            
            raise
    
    async def process_query_stream(
        self,
        user_query: str,
        context: Optional[Dict[str, Any]] = None,
        correlation_id: Optional[str] = None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Process query with streaming support.
        
        Args:
            user_query: User's query text
            context: Optional context dictionary
            correlation_id: Optional correlation ID
            
        Yields:
            Streaming response chunks
        """
        if not correlation_id:
            correlation_id = str(uuid.uuid4())
        set_correlation_id(correlation_id)
        
        try:
            # Validate and classify
            self._validate_query(user_query)
            query_type = await self._classify_query(user_query)
            
            # Yield metadata
            yield {
                "type": "metadata",
                "query_type": query_type,
                "correlation_id": correlation_id,
                "status": "started"
            }
            
            # Process based on type
            if query_type == "sql" and self.sql_streamer:
                # Stream SQL results
                async for chunk in self._stream_sql_query(user_query, context):
                    yield chunk
            else:
                # Stream LLM response
                async for chunk in self._stream_llm_response(user_query, query_type, context):
                    yield chunk
            
            # Yield completion
            yield {
                "type": "metadata",
                "status": "completed",
                "correlation_id": correlation_id
            }
        
        except Exception as e:
            log_error_with_context(e, {"query": user_query[:100]})
            yield {
                "type": "error",
                "error": str(e),
                "correlation_id": correlation_id
            }
    
    async def _process_query_standard(
        self,
        user_query: str,
        query_type: str,
        context: Optional[Dict[str, Any]],
        correlation_id: str,
        use_cache: bool
    ) -> str:
        """Process query using standard (non-streaming) approach."""
        # Build messages for LLM
        messages = [
            {"role": "system", "content": "You are a helpful assistant for procurement data queries."},
            {"role": "user", "content": user_query}
        ]
        
        # Call LLM with caching
        response = await self.llm_service.chat(
            messages=messages,
            query_text=user_query,
            context=context,
            query_type=query_type,
            use_cache=use_cache
        )
        
        return response
    
    async def _get_cached_response(
        self,
        user_query: str,
        context: Optional[Dict[str, Any]]
    ) -> Optional[str]:
        """Get cached response if available."""
        if not self.cache_manager:
            return None
        
        try:
            # This would need the embedding, which requires LLM service
            # For now, return None - this is a simplified version
            return None
        except Exception:
            return None
    
    async def _stream_sql_query(
        self,
        user_query: str,
        context: Optional[Dict[str, Any]]
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream SQL query results."""
        # This would integrate with your SQL generation and execution
        # For now, yield placeholder
        yield {
            "type": "info",
            "message": "SQL streaming integration needed"
        }
    
    async def _stream_llm_response(
        self,
        user_query: str,
        query_type: str,
        context: Optional[Dict[str, Any]]
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream LLM response token by token."""
        # This would use streaming API from OpenAI
        # For now, yield placeholder
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": user_query}
        ]
        
        # Placeholder - would need streaming implementation
        response = await self.llm_service.chat(
            messages=messages,
            query_text=user_query,
            context=context,
            query_type=query_type
        )
        
        # Yield response in chunks (simplified)
        chunk_size = 50
        for i in range(0, len(response), chunk_size):
            yield {
                "type": "chunk",
                "data": response[i:i+chunk_size]
            }
    
    def _validate_query(self, query: str):
        """
        Validate user query.
        
        Args:
            query: Query to validate
            
        Raises:
            ValidationError: If query is invalid
        """
        if not query or not query.strip():
            raise MalformedQueryError("Query cannot be empty", query=query)
        
        if len(query) > 10000:
            raise MalformedQueryError("Query is too long", query=query[:100])
    
    async def _classify_query(self, query: str) -> str:
        """
        Classify query type.
        
        Args:
            query: User query
            
        Returns:
            Query type (math, forecast, general, sql)
        """
        query_lower = query.lower()
        
        # Simple keyword-based classification
        # In production, this could use an LLM or ML model
        if any(word in query_lower for word in ["sum", "average", "count", "calculate", "total"]):
            return "math"
        elif any(word in query_lower for word in ["forecast", "predict", "trend", "future"]):
            return "forecast"
        elif any(word in query_lower for word in ["select", "from", "where", "sql"]):
            return "sql"
        else:
            return "general"

