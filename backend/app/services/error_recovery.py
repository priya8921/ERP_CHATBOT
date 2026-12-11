"""
Error recovery strategies with retry logic, fallbacks, and circuit breakers.
"""
from typing import Optional, Callable, Any, Dict
from functools import wraps
import asyncio
import time
from enum import Enum
import structlog

from app.core.exceptions import (
    LLMError,
    LLMRateLimitError,
    LLMAPIError,
    DatabaseError,
    DatabaseTimeoutError,
    MCPError,
    MCPConnectionError,
)

logger = structlog.get_logger(__name__)


class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"  # Normal operation
    OPEN = "open"  # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if service recovered


class CircuitBreaker:
    """
    Circuit breaker pattern implementation for external services.
    Prevents cascading failures by stopping requests when service is failing.
    """
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: int = 60,
        expected_exception: type = Exception
    ):
        """
        Initialize circuit breaker.
        
        Args:
            failure_threshold: Number of failures before opening circuit
            recovery_timeout: Seconds to wait before attempting recovery
            expected_exception: Exception type that triggers circuit breaker
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        self.failure_count = 0
        self.last_failure_time: Optional[float] = None
        self.state = CircuitState.CLOSED
    
    def call(self, func: Callable, *args, **kwargs):
        """
        Execute function with circuit breaker protection.
        
        Args:
            func: Function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments
            
        Returns:
            Function result
            
        Raises:
            Exception: If circuit is open or function fails
        """
        if self.state == CircuitState.OPEN:
            # Check if recovery timeout has passed
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = CircuitState.HALF_OPEN
                logger.info("circuit_breaker_half_open")
            else:
                raise Exception(f"Circuit breaker is OPEN. Service unavailable.")
        
        try:
            result = func(*args, **kwargs)
            # Success - reset failure count
            if self.state == CircuitState.HALF_OPEN:
                self.state = CircuitState.CLOSED
                self.failure_count = 0
                logger.info("circuit_breaker_closed")
            elif self.state == CircuitState.CLOSED:
                self.failure_count = 0
            return result
        except self.expected_exception as e:
            self._record_failure()
            raise e
    
    async def call_async(self, func: Callable, *args, **kwargs):
        """Async version of call."""
        if self.state == CircuitState.OPEN:
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = CircuitState.HALF_OPEN
                logger.info("circuit_breaker_half_open")
            else:
                raise Exception(f"Circuit breaker is OPEN. Service unavailable.")
        
        try:
            result = await func(*args, **kwargs)
            if self.state == CircuitState.HALF_OPEN:
                self.state = CircuitState.CLOSED
                self.failure_count = 0
                logger.info("circuit_breaker_closed")
            elif self.state == CircuitState.CLOSED:
                self.failure_count = 0
            return result
        except self.expected_exception as e:
            self._record_failure()
            raise e
    
    def _record_failure(self):
        """Record a failure and update circuit state."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN
            logger.warning(
                "circuit_breaker_opened",
                failure_count=self.failure_count,
                threshold=self.failure_threshold
            )


def retry_with_backoff(
    max_retries: int = 3,
    initial_delay: float = 1.0,
    max_delay: float = 60.0,
    exponential_base: float = 2.0,
    retryable_exceptions: tuple = (Exception,)
):
    """
    Decorator for retry logic with exponential backoff.
    
    Args:
        max_retries: Maximum number of retry attempts
        initial_delay: Initial delay in seconds
        max_delay: Maximum delay in seconds
        exponential_base: Base for exponential backoff
        retryable_exceptions: Tuple of exceptions that should trigger retry
    """
    def decorator(func: Callable):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            delay = initial_delay
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except retryable_exceptions as e:
                    last_exception = e
                    
                    if attempt < max_retries:
                        # Calculate delay with exponential backoff
                        delay = min(delay * (exponential_base ** attempt), max_delay)
                        
                        # Special handling for rate limit errors
                        if isinstance(e, LLMRateLimitError) and hasattr(e, "details"):
                            retry_after = e.details.get("retry_after")
                            if retry_after:
                                delay = float(retry_after)
                        
                        logger.warning(
                            "retry_attempt",
                            function=func.__name__,
                            attempt=attempt + 1,
                            max_retries=max_retries,
                            delay=delay,
                            error=str(e)
                        )
                        
                        await asyncio.sleep(delay)
                    else:
                        logger.error(
                            "retry_exhausted",
                            function=func.__name__,
                            attempts=max_retries + 1,
                            error=str(e)
                        )
                        raise
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            delay = initial_delay
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except retryable_exceptions as e:
                    last_exception = e
                    
                    if attempt < max_retries:
                        delay = min(delay * (exponential_base ** attempt), max_delay)
                        
                        if isinstance(e, LLMRateLimitError) and hasattr(e, "details"):
                            retry_after = e.details.get("retry_after")
                            if retry_after:
                                delay = float(retry_after)
                        
                        logger.warning(
                            "retry_attempt",
                            function=func.__name__,
                            attempt=attempt + 1,
                            max_retries=max_retries,
                            delay=delay,
                            error=str(e)
                        )
                        
                        time.sleep(delay)
                    else:
                        logger.error(
                            "retry_exhausted",
                            function=func.__name__,
                            attempts=max_retries + 1,
                            error=str(e)
                        )
                        raise
        
        # Return appropriate wrapper based on function type
        import inspect
        if inspect.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


class ErrorRecovery:
    """Error recovery strategies and fallback mechanisms."""
    
    def __init__(self):
        """Initialize error recovery."""
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
    
    def get_circuit_breaker(self, service_name: str) -> CircuitBreaker:
        """Get or create circuit breaker for a service."""
        if service_name not in self.circuit_breakers:
            self.circuit_breakers[service_name] = CircuitBreaker()
        return self.circuit_breakers[service_name]
    
    async def with_fallback(
        self,
        primary_func: Callable,
        fallback_func: Callable,
        *args,
        **kwargs
    ) -> Any:
        """
        Execute primary function with fallback.
        
        Args:
            primary_func: Primary function to try
            fallback_func: Fallback function if primary fails
            *args: Arguments for functions
            **kwargs: Keyword arguments for functions
            
        Returns:
            Result from primary or fallback function
        """
        try:
            return await primary_func(*args, **kwargs)
        except Exception as e:
            logger.warning(
                "fallback_triggered",
                primary_function=primary_func.__name__,
                fallback_function=fallback_func.__name__,
                error=str(e)
            )
            try:
                return await fallback_func(*args, **kwargs)
            except Exception as fallback_error:
                logger.error(
                    "fallback_failed",
                    fallback_function=fallback_func.__name__,
                    error=str(fallback_error)
                )
                raise fallback_error
    
    async def with_cached_fallback(
        self,
        func: Callable,
        cache_get: Callable,
        *args,
        **kwargs
    ) -> Any:
        """
        Execute function with cached response as fallback.
        
        Args:
            func: Function to execute
            cache_get: Function to get cached result
            *args: Arguments for function
            **kwargs: Keyword arguments for function
            
        Returns:
            Result from function or cache
        """
        try:
            return await func(*args, **kwargs)
        except (LLMError, DatabaseError, MCPError) as e:
            logger.warning(
                "attempting_cached_fallback",
                function=func.__name__,
                error=str(e)
            )
            try:
                cached_result = await cache_get(*args, **kwargs)
                if cached_result:
                    logger.info("cached_fallback_success", function=func.__name__)
                    return cached_result
                else:
                    logger.warning("cached_fallback_no_cache", function=func.__name__)
                    raise e
            except Exception as cache_error:
                logger.error("cached_fallback_error", error=str(cache_error))
                raise e
    
    async def graceful_degradation(
        self,
        func: Callable,
        partial_result_handler: Optional[Callable] = None,
        *args,
        **kwargs
    ) -> Any:
        """
        Execute function with graceful degradation.
        
        Args:
            func: Function to execute
            partial_result_handler: Handler for partial results
            *args: Arguments for function
            **kwargs: Keyword arguments for function
            
        Returns:
            Result or partial result
        """
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            logger.warning(
                "graceful_degradation",
                function=func.__name__,
                error=str(e)
            )
            
            if partial_result_handler:
                try:
                    partial_result = await partial_result_handler(*args, **kwargs)
                    if partial_result:
                        logger.info("partial_result_returned", function=func.__name__)
                        return partial_result
                except Exception as handler_error:
                    logger.error("partial_result_handler_error", error=str(handler_error))
            
            # Return error message as last resort
            return {
                "error": True,
                "message": f"Service temporarily unavailable: {str(e)}",
                "degraded": True
            }

