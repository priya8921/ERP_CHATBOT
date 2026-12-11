"""
Semantic cache implementation for LLM responses using vector similarity search.
Uses Redis with RediSearch for efficient semantic matching.
"""
import hashlib
import json
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import numpy as np
from redis.asyncio import Redis
from redis.commands.search.field import VectorField, TextField, NumericField, TagField
try:  # redis-py >= 6
    from redis.commands.search.index_definition import IndexDefinition, IndexType
except ImportError:  # redis-py 5.x
    from redis.commands.search.indexDefinition import IndexDefinition, IndexType
from redis.commands.search.query import Query
import structlog

logger = structlog.get_logger(__name__)


class SemanticCache:
    """
    Semantic cache that uses vector embeddings to match similar queries.
    Uses cosine similarity to find cached responses for semantically similar queries.
    Lookups only match entries stored with the same context (see `_hash_context`).
    """

    KEY_PREFIX = "cache:llm:v2:"
    
    def __init__(
        self,
        redis_client: Redis,
        similarity_threshold: float = 0.85,
        default_ttl: int = 3600,
        index_name: str = "llm_cache_v2_idx"
    ):
        """
        Initialize semantic cache.
        
        Args:
            redis_client: Async Redis client instance
            similarity_threshold: Minimum cosine similarity for cache hit (0-1)
            default_ttl: Default time-to-live in seconds (1 hour)
            index_name: Name of the RediSearch index
        """
        self.redis = redis_client
        self.similarity_threshold = similarity_threshold
        self.default_ttl = default_ttl
        self.index_name = index_name
        self._index_ensured = False
    
    async def _ensure_index(self):
        """Create RediSearch index if it doesn't exist."""
        if self._index_ensured:
            return
        
        try:
            # Check if index exists
            ft = self.redis.ft(self.index_name)
            await ft.info()
            logger.info("semantic_cache_index_exists", index_name=self.index_name)
            self._index_ensured = True
        except Exception:
            # Create index with vector field for embeddings
            try:
                schema = (
                    VectorField(
                        "embedding",
                        "FLAT",
                        {
                            "TYPE": "FLOAT32",
                            "DIM": 1536,  # OpenAI embedding dimension
                            "DISTANCE_METRIC": "COSINE"
                        }
                    ),
                    TextField("query_text"),
                    TextField("response"),
                    TextField("metadata"),
                    TagField("context_hash"),
                    NumericField("created_at"),
                    NumericField("ttl"),
                )
                
                definition = IndexDefinition(prefix=[self.KEY_PREFIX], index_type=IndexType.HASH)
                ft = self.redis.ft(self.index_name)
                await ft.create_index(
                    fields=schema,
                    definition=definition
                )
                logger.info("semantic_cache_index_created", index_name=self.index_name)
                self._index_ensured = True
            except Exception as e:
                logger.warning("semantic_cache_index_creation_failed", error=str(e), index_name=self.index_name)
                # Don't fail initialization if index creation fails
                self._index_ensured = True
    
    def _generate_cache_key(self, query_embedding: List[float], context_hash: str) -> str:
        """Generate cache key from query embedding and context."""
        # Hash the embedding vector for key generation
        embedding_str = json.dumps(query_embedding, sort_keys=True)
        key_data = f"{embedding_str}:{context_hash}"
        key_hash = hashlib.sha256(key_data.encode()).hexdigest()
        return f"{self.KEY_PREFIX}{key_hash}"
    
    def _hash_context(self, context: Dict[str, Any]) -> str:
        """Generate hash from context dictionary."""
        context_str = json.dumps(context, sort_keys=True)
        return hashlib.md5(context_str.encode()).hexdigest()
    
    async def get(
        self,
        query_embedding: List[float],
        context: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Retrieve cached response using semantic similarity.
        
        Args:
            query_embedding: Vector embedding of the query
            context: Optional context dictionary for cache key generation
            
        Returns:
            Cached response dict with 'response', 'metadata', 'created_at' or None
        """
        # Ensure index exists
        await self._ensure_index()
        
        context = context or {}
        context_hash = self._hash_context(context)
        
        try:
            # Convert embedding to numpy array for query
            query_vector = np.array(query_embedding, dtype=np.float32).tobytes()
            
            # Build similarity search query
            # Using KNN search with cosine distance
            query = (
                Query(f"@context_hash:{{{context_hash}}}=>[KNN 1 @embedding $vec AS distance]")
                .sort_by("distance")
                .return_fields("query_text", "response", "metadata", "created_at", "ttl", "distance")
                .dialect(2)
            )
            
            # Execute search (async)
            ft = self.redis.ft(self.index_name)
            results = await ft.search(
                query,
                query_params={"vec": query_vector}
            )
            
            if results.total == 0:
                logger.debug("semantic_cache_miss", reason="no_results")
                return None
            
            # Get the best match
            best_match = results.docs[0]
            distance = float(best_match.get("distance", 1.0))
            
            # Convert cosine distance to similarity (distance = 1 - similarity)
            similarity = 1.0 - distance
            
            if similarity < self.similarity_threshold:
                logger.debug(
                    "semantic_cache_miss",
                    reason="similarity_below_threshold",
                    similarity=similarity,
                    threshold=self.similarity_threshold
                )
                return None
            
            # Check if cache entry has expired
            created_at = float(best_match.get("created_at", 0))
            ttl = float(best_match.get("ttl", self.default_ttl))
            if datetime.now().timestamp() - created_at > ttl:
                logger.debug("semantic_cache_miss", reason="expired")
                return None
            
            # Parse metadata
            metadata_str = best_match.get("metadata", "{}")
            try:
                metadata = json.loads(metadata_str)
            except json.JSONDecodeError:
                metadata = {}
            
            logger.info(
                "semantic_cache_hit",
                similarity=similarity,
                query_text=best_match.get("query_text", "")[:50]
            )
            
            return {
                "response": best_match.get("response", ""),
                "metadata": metadata,
                "created_at": created_at,
                "similarity": similarity
            }
            
        except Exception as e:
            logger.error("semantic_cache_get_error", error=str(e), exc_info=True)
            return None
    
    async def set(
        self,
        query_text: str,
        query_embedding: List[float],
        response: str,
        context: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        ttl: Optional[int] = None,
        query_type: Optional[str] = None
    ) -> bool:
        """
        Store response in semantic cache.
        
        Args:
            query_text: Original query text
            query_embedding: Vector embedding of the query
            response: LLM response to cache
            context: Optional context dictionary
            metadata: Optional metadata to store with cache entry
            ttl: Time-to-live in seconds (uses default if not provided)
            
        Returns:
            True if successful, False otherwise
        """
        # Ensure index exists
        await self._ensure_index()
        
        context = context or {}
        metadata = dict(metadata or {})
        if query_type:
            metadata["query_type"] = query_type
        ttl = ttl or self.default_ttl
        context_hash = self._hash_context(context)
        
        try:
            cache_key = self._generate_cache_key(query_embedding, context_hash)
            created_at = datetime.now().timestamp()
            
            # Prepare embedding for storage
            embedding_bytes = np.array(query_embedding, dtype=np.float32).tobytes()
            
            # Store in Redis hash (async)
            cache_data = {
                "embedding": embedding_bytes,
                "query_text": query_text,
                "response": response,
                "metadata": json.dumps(metadata),
                "context_hash": context_hash,
                "created_at": str(created_at),
                "ttl": str(ttl)
            }
            
            await self.redis.hset(cache_key, mapping=cache_data)
            await self.redis.expire(cache_key, ttl)
            
            logger.info(
                "semantic_cache_set",
                cache_key=cache_key,
                query_text=query_text[:50],
                ttl=ttl
            )
            
            return True
            
        except Exception as e:
            logger.error("semantic_cache_set_error", error=str(e), exc_info=True)
            return False
    
    async def invalidate(self, pattern: str = "*") -> int:
        """
        Invalidate cache entries matching pattern.
        
        Args:
            pattern: Redis key pattern to match
            
        Returns:
            Number of keys deleted
        """
        try:
            keys = []
            async for key in self.redis.scan_iter(match=f"cache:llm:{pattern}"):
                keys.append(key)
            
            if keys:
                deleted = await self.redis.delete(*keys)
                logger.info("semantic_cache_invalidated", pattern=pattern, count=deleted)
                return deleted
            return 0
        except Exception as e:
            logger.error("semantic_cache_invalidate_error", error=str(e), exc_info=True)
            return 0
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        try:
            await self._ensure_index()
            ft = self.redis.ft(self.index_name)
            info = await ft.info()
            
            keys = []
            async for key in self.redis.scan_iter(match="cache:llm:*"):
                keys.append(key)
            
            return {
                "index_name": self.index_name,
                "total_keys": len(keys),
                "index_info": info,
                "similarity_threshold": self.similarity_threshold,
                "default_ttl": self.default_ttl
            }
        except Exception as e:
            logger.error("semantic_cache_stats_error", error=str(e), exc_info=True)
            return {}
