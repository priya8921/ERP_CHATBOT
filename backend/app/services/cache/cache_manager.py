"""
Cache manager with TTL management, invalidation strategies, and statistics tracking.
"""
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from redis import Redis
import structlog

from .semantic_cache import SemanticCache

logger = structlog.get_logger(__name__)


class CacheManager:
    """
    Manages caching operations including TTL, invalidation, warming, and statistics.
    """
    
    def __init__(
        self,
        redis_client: Redis,
        semantic_cache: SemanticCache,
        default_ttl: int = 3600
    ):
        """
        Initialize cache manager.
        
        Args:
            redis_client: Redis client instance
            semantic_cache: SemanticCache instance
            default_ttl: Default TTL in seconds
        """
        self.redis = redis_client
        self.semantic_cache = semantic_cache
        self.default_ttl = default_ttl
        self.stats_key = "cache:stats"
        self._initialize_stats()
    
    def _initialize_stats(self):
        """Initialize cache statistics in Redis."""
        if not self.redis.exists(self.stats_key):
            stats = {
                "hits": 0,
                "misses": 0,
                "sets": 0,
                "invalidations": 0,
                "last_reset": datetime.now().isoformat()
            }
            self.redis.hset(self.stats_key, mapping={k: str(v) for k, v in stats.items()})
    
    async def get_ttl_for_query_type(self, query_type: str) -> int:
        """
        Get TTL for specific query type.
        
        Args:
            query_type: Type of query (e.g., 'math', 'forecast', 'general')
            
        Returns:
            TTL in seconds
        """
        # Different TTLs based on query type
        ttl_map = {
            "math": 1800,  # 30 minutes - calculations may change
            "forecast": 3600,  # 1 hour - forecasts are time-sensitive
            "general": 7200,  # 2 hours - general queries can be cached longer
            "sql": 1800,  # 30 minutes - data may change
        }
        return ttl_map.get(query_type, self.default_ttl)
    
    async def get(
        self,
        query_embedding: List[float],
        context: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Get cached response and update statistics.
        
        Args:
            query_embedding: Query embedding vector
            context: Optional context dictionary
            
        Returns:
            Cached response or None
        """
        result = await self.semantic_cache.get(query_embedding, context)
        
        if result:
            self._increment_stat("hits")
            logger.debug("cache_hit")
        else:
            self._increment_stat("misses")
            logger.debug("cache_miss")
        
        return result
    
    async def set(
        self,
        query_text: str,
        query_embedding: List[float],
        response: str,
        context: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        query_type: Optional[str] = None,
        ttl: Optional[int] = None
    ) -> bool:
        """
        Store response in cache with appropriate TTL.
        
        Args:
            query_text: Original query text
            query_embedding: Query embedding vector
            response: Response to cache
            context: Optional context dictionary
            metadata: Optional metadata
            query_type: Type of query for TTL determination
            ttl: Explicit TTL override
            
        Returns:
            True if successful
        """
        if ttl is None and query_type:
            ttl = await self.get_ttl_for_query_type(query_type)
        
        success = await self.semantic_cache.set(
            query_text=query_text,
            query_embedding=query_embedding,
            response=response,
            context=context,
            metadata=metadata,
            ttl=ttl or self.default_ttl
        )
        
        if success:
            self._increment_stat("sets")
        
        return success
    
    def _increment_stat(self, stat_name: str):
        """Increment a cache statistic."""
        try:
            self.redis.hincrby(self.stats_key, stat_name, 1)
        except Exception as e:
            logger.error("cache_stat_increment_error", stat=stat_name, error=str(e))
    
    async def invalidate(
        self,
        pattern: str = "*",
        reason: Optional[str] = None
    ) -> int:
        """
        Invalidate cache entries.
        
        Args:
            pattern: Pattern to match cache keys
            reason: Reason for invalidation (for logging)
            
        Returns:
            Number of keys invalidated
        """
        count = await self.semantic_cache.invalidate(pattern)
        
        if count > 0:
            self._increment_stat("invalidations")
            logger.info("cache_invalidated", pattern=pattern, count=count, reason=reason)
        
        return count
    
    async def invalidate_by_data_change(
        self,
        table_name: str,
        operation: str = "UPDATE"
    ):
        """
        Invalidate cache when underlying data changes.
        
        Args:
            table_name: Name of the table that changed
            operation: Type of operation (INSERT, UPDATE, DELETE)
        """
        # Invalidate caches related to this table
        # This is a simple implementation - can be enhanced with table-query mapping
        pattern = f"*{table_name}*"
        await self.invalidate(pattern, reason=f"data_change_{operation}_{table_name}")
    
    async def warm_cache(self, common_queries: List[Dict[str, Any]]):
        """
        Warm cache with common queries.
        
        Args:
            common_queries: List of dicts with 'query_text', 'query_embedding', 'response'
        """
        logger.info("cache_warming_started", query_count=len(common_queries))
        
        warmed = 0
        for query_data in common_queries:
            try:
                success = await self.set(
                    query_text=query_data.get("query_text", ""),
                    query_embedding=query_data.get("query_embedding", []),
                    response=query_data.get("response", ""),
                    metadata=query_data.get("metadata", {}),
                    query_type=query_data.get("query_type", "general")
                )
                if success:
                    warmed += 1
            except Exception as e:
                logger.error("cache_warming_error", error=str(e), query=query_data.get("query_text", ""))
        
        logger.info("cache_warming_completed", warmed=warmed, total=len(common_queries))
    
    async def get_statistics(self) -> Dict[str, Any]:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache statistics
        """
        try:
            stats = self.redis.hgetall(self.stats_key)
            stats = {k.decode(): int(v.decode()) if v.decode().isdigit() else v.decode() 
                    for k, v in stats.items()}
            
            # Calculate hit rate
            hits = stats.get("hits", 0)
            misses = stats.get("misses", 0)
            total = hits + misses
            hit_rate = (hits / total * 100) if total > 0 else 0.0
            
            # Get semantic cache stats
            semantic_stats = await self.semantic_cache.get_stats()
            
            return {
                "hits": hits,
                "misses": misses,
                "sets": stats.get("sets", 0),
                "invalidations": stats.get("invalidations", 0),
                "hit_rate": round(hit_rate, 2),
                "total_requests": total,
                "last_reset": stats.get("last_reset", ""),
                "semantic_cache": semantic_stats
            }
        except Exception as e:
            logger.error("cache_statistics_error", error=str(e), exc_info=True)
            return {}
    
    async def reset_statistics(self):
        """Reset cache statistics."""
        self._initialize_stats()
        logger.info("cache_statistics_reset")
    
    async def cleanup_expired(self) -> int:
        """
        Clean up expired cache entries (Redis handles this automatically, but this is for manual cleanup).
        
        Returns:
            Number of keys cleaned
        """
        # Redis automatically expires keys, but we can scan for any that might have slipped through
        try:
            keys = list(self.redis.scan_iter(match="cache:llm:*"))
            cleaned = 0
            
            for key in keys:
                if not self.redis.exists(key):
                    cleaned += 1
            
            if cleaned > 0:
                logger.info("cache_cleanup_completed", cleaned=cleaned)
            
            return cleaned
        except Exception as e:
            logger.error("cache_cleanup_error", error=str(e), exc_info=True)
            return 0

