"""
Cache configuration settings.
"""
from typing import Dict, Any
from pydantic import Field
from pydantic_settings import BaseSettings
import structlog

logger = structlog.get_logger(__name__)


class CacheConfig(BaseSettings):
    """Cache configuration settings."""
    
    # Redis settings
    redis_host: str = Field(default="localhost", env="REDIS_HOST")
    redis_port: int = Field(default=6379, env="REDIS_PORT")
    redis_db: int = Field(default=0, env="REDIS_DB")
    redis_password: str = Field(default="", env="REDIS_PASSWORD")
    redis_ssl: bool = Field(default=False, env="REDIS_SSL")
    
    # Connection pool settings
    redis_max_connections: int = Field(default=50, env="REDIS_MAX_CONNECTIONS")
    redis_socket_timeout: int = Field(default=5, env="REDIS_SOCKET_TIMEOUT")
    redis_socket_connect_timeout: int = Field(default=5, env="REDIS_SOCKET_CONNECT_TIMEOUT")
    
    # Semantic cache settings
    semantic_similarity_threshold: float = Field(default=0.95, env="SEMANTIC_SIMILARITY_THRESHOLD")
    semantic_cache_index_name: str = Field(default="llm_cache_v2_idx", env="SEMANTIC_CACHE_INDEX_NAME")
    embedding_dimension: int = Field(default=1536, env="EMBEDDING_DIMENSION")  # OpenAI default
    
    # TTL settings (in seconds)
    default_ttl: int = Field(default=3600, env="CACHE_DEFAULT_TTL")  # 1 hour
    math_query_ttl: int = Field(default=1800, env="CACHE_MATH_QUERY_TTL")  # 30 minutes
    forecast_query_ttl: int = Field(default=3600, env="CACHE_FORECAST_QUERY_TTL")  # 1 hour
    general_query_ttl: int = Field(default=7200, env="CACHE_GENERAL_QUERY_TTL")  # 2 hours
    sql_query_ttl: int = Field(default=1800, env="CACHE_SQL_QUERY_TTL")  # 30 minutes
    
    # Cache size limits
    max_cache_size_mb: int = Field(default=1024, env="MAX_CACHE_SIZE_MB")  # 1GB
    cache_eviction_policy: str = Field(default="allkeys-lru", env="CACHE_EVICTION_POLICY")
    
    # Cache warming
    enable_cache_warming: bool = Field(default=False, env="ENABLE_CACHE_WARMING")
    cache_warming_queries_file: str = Field(default="", env="CACHE_WARMING_QUERIES_FILE")
    
    model_config = {
        "env_file": ".env",
        "case_sensitive": False,
        "extra": "ignore"  # Ignore extra fields from environment variables
    }
    
    def get_redis_url(self) -> str:
        """Get Redis connection URL."""
        protocol = "rediss" if self.redis_ssl else "redis"
        auth = f":{self.redis_password}@" if self.redis_password else ""
        return f"{protocol}://{auth}{self.redis_host}:{self.redis_port}/{self.redis_db}"
    
    def get_ttl_map(self) -> Dict[str, int]:
        """Get TTL mapping for query types."""
        return {
            "math": self.math_query_ttl,
            "forecast": self.forecast_query_ttl,
            "general": self.general_query_ttl,
            "sql": self.sql_query_ttl,
        }
    
    def get_redis_connection_params(self) -> Dict[str, Any]:
        """Get Redis connection parameters."""
        params = {
            "host": self.redis_host,
            "port": self.redis_port,
            "db": self.redis_db,
            "max_connections": self.redis_max_connections,
            "socket_timeout": self.redis_socket_timeout,
            "socket_connect_timeout": self.redis_socket_connect_timeout,
        }
        
        if self.redis_password:
            params["password"] = self.redis_password
        
        if self.redis_ssl:
            params["ssl"] = True
        
        return params

