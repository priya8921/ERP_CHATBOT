"""
Context-aware logger utilities with request IDs and performance logging.
"""
import time
import functools
from typing import Callable, Any
import structlog
from app.core.logging_config import get_logger, set_correlation_id, get_correlation_id

logger = get_logger(__name__)


def log_performance(func: Callable = None, *, log_args: bool = False):
    """
    Decorator to log function performance.
    
    Args:
        func: Function to decorate
        log_args: Whether to log function arguments
    """
    def decorator(f: Callable):
        @functools.wraps(f)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            correlation_id = get_correlation_id()
            func_name = f"{f.__module__}.{f.__name__}"
            
            log = logger.bind(
                function=func_name,
                correlation_id=correlation_id
            )
            
            if log_args:
                log.debug("function_call_start", args=str(args)[:200], kwargs=str(kwargs)[:200])
            else:
                log.debug("function_call_start")
            
            try:
                result = await f(*args, **kwargs)
                duration = time.time() - start_time
                log.info(
                    "function_call_complete",
                    duration_seconds=round(duration, 3)
                )
                return result
            except Exception as e:
                duration = time.time() - start_time
                log.error(
                    "function_call_error",
                    duration_seconds=round(duration, 3),
                    error=str(e),
                    error_type=type(e).__name__
                )
                raise
        
        @functools.wraps(f)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            correlation_id = get_correlation_id()
            func_name = f"{f.__module__}.{f.__name__}"
            
            log = logger.bind(
                function=func_name,
                correlation_id=correlation_id
            )
            
            if log_args:
                log.debug("function_call_start", args=str(args)[:200], kwargs=str(kwargs)[:200])
            else:
                log.debug("function_call_start")
            
            try:
                result = f(*args, **kwargs)
                duration = time.time() - start_time
                log.info(
                    "function_call_complete",
                    duration_seconds=round(duration, 3)
                )
                return result
            except Exception as e:
                duration = time.time() - start_time
                log.error(
                    "function_call_error",
                    duration_seconds=round(duration, 3),
                    error=str(e),
                    error_type=type(e).__name__
                )
                raise
        
        import inspect
        if inspect.iscoroutinefunction(f):
            return async_wrapper
        else:
            return sync_wrapper
    
    if func is None:
        return decorator
    else:
        return decorator(func)


def log_calculation_result(
    calculation_type: str,
    result: Any,
    formula: str = None,
    metadata: dict = None
):
    """
    Log calculation result for audit purposes.
    
    Args:
        calculation_type: Type of calculation (sql, python, formula)
        result: Calculation result
        formula: Formula or query used
        metadata: Additional metadata
    """
    correlation_id = get_correlation_id()
    log = logger.bind(
        correlation_id=correlation_id,
        calculation_type=calculation_type
    )
    
    log_data = {
        "result": str(result)[:500],  # Truncate for safety
        "metadata": metadata or {}
    }
    
    if formula:
        log_data["formula"] = formula[:200]
    
    log.info("calculation_result", **log_data)


def log_error_with_context(
    error: Exception,
    context: dict = None,
    include_traceback: bool = True
):
    """
    Log error with full context.
    
    Args:
        error: Exception to log
        context: Additional context
        include_traceback: Whether to include traceback
    """
    correlation_id = get_correlation_id()
    log = logger.bind(
        correlation_id=correlation_id,
        error_type=type(error).__name__,
        error_message=str(error),
        **(context or {})
    )
    
    if include_traceback:
        import traceback
        log.error("error_with_traceback", traceback=traceback.format_exc())
    else:
        log.error("error_occurred")

