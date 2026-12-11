"""
Base agent class for all agents in the system.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import structlog

logger = structlog.get_logger(__name__)


class BaseAgent(ABC):
    """
    Base class for all agents.
    Provides common functionality like caching, error handling, metrics.
    """
    
    def __init__(
        self,
        agent_name: str,
        cache: Optional[Any] = None
    ):
        """
        Initialize base agent.
        
        Args:
            agent_name: Name of the agent
            cache: Optional cache instance
        """
        self.agent_name = agent_name
        self.cache = cache
    
    @abstractmethod
    async def process(self, input_data: Any, context: Optional[Dict[str, Any]] = None) -> Any:
        """
        Process input and return result.
        
        Args:
            input_data: Input to process
            context: Optional context
            
        Returns:
            Processing result
        """
        pass
    
    async def execute_with_cache(
        self,
        cache_key: str,
        process_func,
        *args,
        **kwargs
    ) -> Any:
        """
        Execute agent with caching.
        
        Args:
            cache_key: Cache key
            process_func: Function to execute
            *args: Positional arguments
            **kwargs: Keyword arguments
            
        Returns:
            Result (from cache or fresh)
        """
        # Check cache
        if self.cache:
            try:
                cached_result = await self.cache.get(cache_key)
                if cached_result:
                    logger.info("agent_cache_hit", agent=self.agent_name, cache_key=cache_key[:50])
                    return cached_result
            except Exception as e:
                logger.warning("agent_cache_check_error", agent=self.agent_name, error=str(e))
        
        # Execute agent
        result = await process_func(*args, **kwargs)
        
        # Cache result
        if self.cache:
            try:
                await self.cache.set(cache_key, result)
            except Exception as e:
                logger.warning("agent_cache_set_error", agent=self.agent_name, error=str(e))
        
        return result

