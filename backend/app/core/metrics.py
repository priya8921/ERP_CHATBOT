"""
Prometheus metrics collection for observability.
"""
from prometheus_client import (
    Counter,
    Histogram,
    Gauge,
    Summary,
    generate_latest,
    CONTENT_TYPE_LATEST,
)
from typing import Optional
import time
from functools import wraps
import structlog

logger = structlog.get_logger(__name__)

# Query performance metrics
query_latency = Histogram(
    "query_latency_seconds",
    "Query processing latency in seconds",
    ["query_type", "status"],
    buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0]
)

query_throughput = Counter(
    "query_total",
    "Total number of queries processed",
    ["query_type", "status"]
)

query_duration = Summary(
    "query_duration_seconds",
    "Query duration summary",
    ["query_type"]
)

# Calculation accuracy metrics
calculation_errors = Counter(
    "calculation_errors_total",
    "Total calculation errors",
    ["calculation_type", "error_type"]
)

calculation_validations = Counter(
    "calculation_validations_total",
    "Total calculation validations",
    ["calculation_type", "validation_result"]
)

# System health metrics
db_connection_pool_size = Gauge(
    "db_connection_pool_size",
    "Database connection pool size",
    ["pool_name"]
)

db_connection_pool_active = Gauge(
    "db_connection_pool_active",
    "Active database connections",
    ["pool_name"]
)

db_connection_pool_idle = Gauge(
    "db_connection_pool_idle",
    "Idle database connections",
    ["pool_name"]
)

memory_usage_bytes = Gauge(
    "memory_usage_bytes",
    "Memory usage in bytes",
    ["type"]  # type: heap, rss, etc.
)

cpu_usage_percent = Gauge(
    "cpu_usage_percent",
    "CPU usage percentage"
)

# LLM metrics
llm_api_calls = Counter(
    "llm_api_calls_total",
    "Total LLM API calls",
    ["provider", "model", "status"]
)

llm_api_latency = Histogram(
    "llm_api_latency_seconds",
    "LLM API call latency",
    ["provider", "model"],
    buckets=[0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
)

llm_tokens_used = Counter(
    "llm_tokens_total",
    "Total tokens used",
    ["provider", "model", "type"]  # type: prompt, completion
)

# Additional metrics for chat endpoint (using existing metrics where possible)
# query_total already exists as query_throughput
# cache_hits_total already exists as cache_hits
# llm_tokens_total already exists as llm_tokens_used

llm_cost_usd = Counter(
    "llm_cost_usd_total",
    "Total LLM cost in USD",
    ["provider", "model"]
)

# Cache metrics
cache_hits = Counter(
    "cache_hits_total",
    "Total cache hits",
    ["cache_type"]
)

cache_misses = Counter(
    "cache_misses_total",
    "Total cache misses",
    ["cache_type"]
)

cache_evictions = Counter(
    "cache_evictions_total",
    "Total cache evictions",
    ["cache_type"]
)

cache_size_bytes = Gauge(
    "cache_size_bytes",
    "Cache size in bytes",
    ["cache_type"]
)


class MetricsCollector:
    """Helper class for collecting metrics."""
    
    @staticmethod
    def record_query(
        query_type: str,
        duration: float,
        status: str = "success"
    ):
        """
        Record query metrics.
        
        Args:
            query_type: Type of query (math, forecast, general, sql)
            duration: Query duration in seconds
            status: Query status (success, error, timeout)
        """
        query_latency.labels(query_type=query_type, status=status).observe(duration)
        query_throughput.labels(query_type=query_type, status=status).inc()
        query_duration.labels(query_type=query_type).observe(duration)
    
    @staticmethod
    def record_calculation_error(
        calculation_type: str,
        error_type: str
    ):
        """
        Record calculation error.
        
        Args:
            calculation_type: Type of calculation (sql, python, formula)
            error_type: Type of error (division_by_zero, overflow, nan, etc.)
        """
        calculation_errors.labels(
            calculation_type=calculation_type,
            error_type=error_type
        ).inc()
    
    @staticmethod
    def record_calculation_validation(
        calculation_type: str,
        validation_result: str
    ):
        """
        Record calculation validation.
        
        Args:
            calculation_type: Type of calculation
            validation_result: Validation result (valid, invalid, warning)
        """
        calculation_validations.labels(
            calculation_type=calculation_type,
            validation_result=validation_result
        ).inc()
    
    @staticmethod
    def update_db_pool_metrics(
        pool_name: str,
        size: int,
        active: int,
        idle: int
    ):
        """
        Update database connection pool metrics.
        
        Args:
            pool_name: Name of the connection pool
            size: Total pool size
            active: Active connections
            idle: Idle connections
        """
        db_connection_pool_size.labels(pool_name=pool_name).set(size)
        db_connection_pool_active.labels(pool_name=pool_name).set(active)
        db_connection_pool_idle.labels(pool_name=pool_name).set(idle)
    
    @staticmethod
    def update_memory_usage(memory_type: str, bytes_value: int):
        """
        Update memory usage metric.
        
        Args:
            memory_type: Type of memory (heap, rss, etc.)
            bytes_value: Memory usage in bytes
        """
        memory_usage_bytes.labels(type=memory_type).set(bytes_value)
    
    @staticmethod
    def update_cpu_usage(percent: float):
        """
        Update CPU usage metric.
        
        Args:
            percent: CPU usage percentage
        """
        cpu_usage_percent.set(percent)
    
    @staticmethod
    def record_llm_api_call(
        provider: str,
        model: str,
        duration: float,
        status: str = "success"
    ):
        """
        Record LLM API call metrics.
        
        Args:
            provider: LLM provider (openai, anthropic, etc.)
            model: Model name
            duration: API call duration in seconds
            status: Call status (success, error, rate_limit)
        """
        llm_api_calls.labels(provider=provider, model=model, status=status).inc()
        llm_api_latency.labels(provider=provider, model=model).observe(duration)
    
    @staticmethod
    def record_llm_tokens(
        provider: str,
        model: str,
        token_type: str,
        count: int
    ):
        """
        Record LLM token usage.
        
        Args:
            provider: LLM provider
            model: Model name
            token_type: Token type (prompt, completion)
            count: Number of tokens
        """
        llm_tokens_used.labels(
            provider=provider,
            model=model,
            type=token_type
        ).inc(count)
    
    @staticmethod
    def record_llm_cost(
        provider: str,
        model: str,
        cost_usd: float
    ):
        """
        Record LLM cost.
        
        Args:
            provider: LLM provider
            model: Model name
            cost_usd: Cost in USD
        """
        llm_cost_usd.labels(provider=provider, model=model).inc(cost_usd)
    
    @staticmethod
    def record_cache_hit(cache_type: str = "semantic"):
        """Record cache hit."""
        cache_hits.labels(cache_type=cache_type).inc()
    
    @staticmethod
    def record_cache_miss(cache_type: str = "semantic"):
        """Record cache miss."""
        cache_misses.labels(cache_type=cache_type).inc()
    
    @staticmethod
    def record_cache_eviction(cache_type: str = "semantic"):
        """Record cache eviction."""
        cache_evictions.labels(cache_type=cache_type).inc()
    
    @staticmethod
    def update_cache_size(cache_type: str, bytes_value: int):
        """
        Update cache size metric.
        
        Args:
            cache_type: Type of cache
            bytes_value: Cache size in bytes
        """
        cache_size_bytes.labels(cache_type=cache_type).set(bytes_value)


def track_performance(query_type: str = "general"):
    """
    Decorator to track function performance with metrics.
    
    Args:
        query_type: Type of query for metrics labeling
    """
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            status = "success"
            
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                status = "error"
                raise
            finally:
                duration = time.time() - start_time
                MetricsCollector.record_query(query_type, duration, status)
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            status = "success"
            
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                status = "error"
                raise
            finally:
                duration = time.time() - start_time
                MetricsCollector.record_query(query_type, duration, status)
        
        import inspect
        if inspect.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def get_metrics() -> bytes:
    """
    Get Prometheus metrics in text format.
    
    Returns:
        Metrics in Prometheus text format
    """
    return generate_latest()

