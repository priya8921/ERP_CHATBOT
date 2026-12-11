"""
Schema cache to avoid loading database schema on every request.
Schema information is static and can be cached for the lifetime of the application.
"""
from typing import List, Dict, Optional
import structlog
import asyncpg
from datetime import datetime, timedelta

logger = structlog.get_logger(__name__)


class SchemaCache:
    """
    Caches database schema information to avoid repeated queries.
    """
    
    def __init__(self, db_pool: asyncpg.Pool, cache_ttl_seconds: int = 3600):
        """
        Initialize schema cache.
        
        Args:
            db_pool: Database connection pool
            cache_ttl_seconds: Cache TTL in seconds (default 1 hour)
        """
        self.db_pool = db_pool
        self.cache_ttl = timedelta(seconds=cache_ttl_seconds)
        self._cached_tables: Optional[List[str]] = None
        self._cache_timestamp: Optional[datetime] = None
        self._table_structures: Dict[str, Dict] = {}
    
    async def get_tables(self) -> List[str]:
        """
        Get list of table names (cached).
        
        Returns:
            List of table names
        """
        # Check if cache is valid
        if self._cached_tables is not None and self._cache_timestamp:
            if datetime.now() - self._cache_timestamp < self.cache_ttl:
                return self._cached_tables
        
        # Load from database
        try:
            async with self.db_pool.acquire() as conn:
                tables = await conn.fetch("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public'
                    ORDER BY table_name
                """)
                self._cached_tables = [row['table_name'] for row in tables]
                self._cache_timestamp = datetime.now()
                logger.info("schema_cache_refreshed", table_count=len(self._cached_tables))
                return self._cached_tables
        except Exception as e:
            logger.warning("schema_cache_load_error", error=str(e))
            # Return cached value if available, even if expired
            if self._cached_tables:
                return self._cached_tables
            return []
    
    async def get_table_structure(self, table_name: str) -> Optional[Dict]:
        """
        Get table structure (columns, types, etc.) - cached.
        
        Args:
            table_name: Name of the table
            
        Returns:
            Dictionary with table structure or None
        """
        # Check cache first
        if table_name in self._table_structures:
            return self._table_structures[table_name]
        
        # Load from database
        try:
            async with self.db_pool.acquire() as conn:
                columns = await conn.fetch("""
                    SELECT 
                        column_name,
                        data_type,
                        is_nullable,
                        column_default
                    FROM information_schema.columns
                    WHERE table_schema = 'public' AND table_name = $1
                    ORDER BY ordinal_position
                """, table_name)
                
                structure = {
                    "table_name": table_name,
                    "columns": [
                        {
                            "name": row['column_name'],
                            "type": row['data_type'],
                            "nullable": row['is_nullable'] == 'YES',
                            "default": row['column_default']
                        }
                        for row in columns
                    ]
                }
                
                self._table_structures[table_name] = structure
                return structure
        except Exception as e:
            logger.warning("table_structure_load_error", table=table_name, error=str(e))
            return None
    
    def invalidate(self):
        """Invalidate cache (force refresh on next access)."""
        self._cached_tables = None
        self._cache_timestamp = None
        self._table_structures.clear()
        logger.info("schema_cache_invalidated")


# Global schema cache instance (initialized at startup)
_schema_cache: Optional[SchemaCache] = None


def get_schema_cache(db_pool: asyncpg.Pool) -> SchemaCache:
    """
    Get or create global schema cache instance.
    
    Args:
        db_pool: Database connection pool
        
    Returns:
        SchemaCache instance
    """
    global _schema_cache
    if _schema_cache is None:
        _schema_cache = SchemaCache(db_pool)
    return _schema_cache



