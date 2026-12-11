"""
LLM service with semantic cache integration.
"""
from typing import Optional, Dict, Any, List
import time
import hashlib
import json
import structlog
from openai import OpenAI
from openai.types.chat import ChatCompletion

from app.services.cache import CacheManager
from app.core.exceptions import (
    LLMError,
    LLMAPIError,
    LLMRateLimitError,
    LLMInvalidResponseError,
    LLMTokenLimitError,
)
from app.core.metrics import MetricsCollector
from app.services.error_recovery import retry_with_backoff
from app.utils.logger import log_performance

logger = structlog.get_logger(__name__)


class LLMService:
    """
    LLM service with semantic caching and error handling.
    """
    
    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4",
        cache_manager: Optional[CacheManager] = None,
        embedding_model: str = "text-embedding-3-small"
    ):
        """
        Initialize LLM service.
        
        Args:
            api_key: OpenAI API key
            model: LLM model name
            cache_manager: Cache manager instance
            embedding_model: Embedding model for semantic cache
        """
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.cache_manager = cache_manager
        self.embedding_model = embedding_model
    
    async def get_embedding(self, text: str) -> List[float]:
        """
        Get embedding for text with caching (24-hour TTL).
        Embeddings are deterministic, so caching is safe and reduces API calls by ~80%.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector
        """
        # Check embedding cache first (24-hour TTL - embeddings are deterministic)
        if self.cache_manager and hasattr(self.cache_manager, 'redis'):
            try:
                cache_key = f"emb:{hashlib.md5(text.encode()).hexdigest()}"
                cached_embedding = await self.cache_manager.redis.get(cache_key)
                if cached_embedding:
                    logger.debug("embedding_cache_hit", text=text[:50])
                    MetricsCollector.record_cache_hit()  # Track embedding cache hits
                    return json.loads(cached_embedding)
            except Exception as e:
                logger.debug("embedding_cache_check_error", error=str(e))
                # Continue to API call if cache check fails (non-critical)
        
        # Get from API
        try:
            response = self.client.embeddings.create(
                model=self.embedding_model,
                input=text
            )
            embedding = response.data[0].embedding
            
            # Cache embedding (24-hour TTL - embeddings are deterministic)
            if self.cache_manager and hasattr(self.cache_manager, 'redis'):
                try:
                    cache_key = f"emb:{hashlib.md5(text.encode()).hexdigest()}"
                    await self.cache_manager.redis.setex(
                        cache_key,
                        86400,  # 24 hours
                        json.dumps(embedding)
                    )
                    logger.debug("embedding_cached", text=text[:50])
                except Exception as e:
                    logger.debug("embedding_cache_store_error", error=str(e))
                    # Non-critical - continue even if caching fails
            
            return embedding
        except Exception as e:
            logger.error("embedding_error", error=str(e), exc_info=True)
            raise LLMError(f"Failed to get embedding: {str(e)}", provider="openai")
    
    @log_performance
    async def chat(
        self,
        messages: List[Dict[str, str]],
        query_text: str,
        context: Optional[Dict[str, Any]] = None,
        query_type: Optional[str] = None,
        use_cache: bool = True,
        **kwargs
    ) -> str:
        """
        Chat completion with semantic caching.
        
        Args:
            messages: Chat messages
            query_text: User query text for caching
            context: Optional context for cache key
            query_type: Type of query for cache TTL
            use_cache: Whether to use cache
            **kwargs: Additional OpenAI API parameters
            
        Returns:
            LLM response text
        """
        # Check cache first
        if use_cache and self.cache_manager:
            try:
                query_embedding = await self.get_embedding(query_text)
                cached_response = await self.cache_manager.get(
                    query_embedding=query_embedding,
                    context=context
                )
                
                if cached_response:
                    MetricsCollector.record_cache_hit()
                    logger.info(
                        "llm_cache_hit",
                        query_text=query_text[:50],
                        similarity=cached_response.get("similarity")
                    )
                    return cached_response["response"]
                else:
                    MetricsCollector.record_cache_miss()
            except Exception as e:
                logger.warning("cache_check_error", error=str(e))
                # Continue without cache on error
        
        # Call LLM API
        start_time = time.time()
        try:
            response = await self._call_llm_api(messages, **kwargs)
            duration = time.time() - start_time
            
            # Record metrics
            MetricsCollector.record_llm_api_call(
                provider="openai",
                model=self.model,
                duration=duration,
                status="success"
            )
            
            # Extract response text
            response_text = response.choices[0].message.content
            
            # Cache the response
            if use_cache and self.cache_manager:
                try:
                    query_embedding = await self.get_embedding(query_text)
                    await self.cache_manager.set(
                        query_text=query_text,
                        query_embedding=query_embedding,
                        response=response_text,
                        context=context,
                        query_type=query_type,
                        metadata={
                            "model": self.model,
                            "tokens_used": response.usage.total_tokens if response.usage else None
                        }
                    )
                except Exception as e:
                    logger.warning("cache_set_error", error=str(e))
            
            # Record token usage
            if response.usage:
                MetricsCollector.record_llm_tokens(
                    provider="openai",
                    model=self.model,
                    token_type="prompt",
                    count=response.usage.prompt_tokens
                )
                MetricsCollector.record_llm_tokens(
                    provider="openai",
                    model=self.model,
                    token_type="completion",
                    count=response.usage.completion_tokens
                )
            
            return response_text
            
        except Exception as e:
            duration = time.time() - start_time
            MetricsCollector.record_llm_api_call(
                provider="openai",
                model=self.model,
                duration=duration,
                status="error"
            )
            raise self._handle_llm_error(e)
    
    @retry_with_backoff(
        max_retries=3,
        retryable_exceptions=(LLMAPIError, LLMRateLimitError)
    )
    async def _call_llm_api(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> ChatCompletion:
        """
        Call LLM API with error handling.
        
        Args:
            messages: Chat messages
            **kwargs: Additional API parameters
            
        Returns:
            ChatCompletion response
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                **kwargs
            )
            return response
        except Exception as e:
            raise self._handle_llm_error(e)
    
    def _handle_llm_error(self, error: Exception) -> LLMError:
        """
        Convert LLM API errors to custom exceptions.
        
        Args:
            error: Original exception
            
        Returns:
            Custom LLM error exception
        """
        error_str = str(error)
        error_type = type(error).__name__
        
        if "rate limit" in error_str.lower() or "429" in error_str:
            # Extract retry_after if available
            retry_after = None
            if hasattr(error, "response") and hasattr(error.response, "headers"):
                retry_after = error.response.headers.get("retry-after")
            
            return LLMRateLimitError(
                "LLM API rate limit exceeded",
                provider="openai",
                model=self.model,
                retry_after=int(retry_after) if retry_after else None,
                original_error=error
            )
        
        elif "token" in error_str.lower() and "limit" in error_str.lower():
            # Extract token information if available
            token_count = None
            max_tokens = None
            # This would need to be parsed from the error message
            return LLMTokenLimitError(
                "Token limit exceeded",
                provider="openai",
                model=self.model,
                token_count=token_count,
                max_tokens=max_tokens,
                original_error=error
            )
        
        elif "invalid" in error_str.lower() or "malformed" in error_str.lower():
            return LLMInvalidResponseError(
                "LLM returned invalid response",
                provider="openai",
                model=self.model,
                response=error_str,
                original_error=error
            )
        
        else:
            status_code = None
            if hasattr(error, "status_code"):
                status_code = error.status_code
            
            return LLMAPIError(
                f"LLM API error: {error_str}",
                provider="openai",
                model=self.model,
                status_code=status_code,
                response_body=error_str,
                original_error=error
            )

