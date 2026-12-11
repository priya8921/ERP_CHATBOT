"""
SQL Generation Agent - Uses LangChain SQL agent for complex SQL generation.
"""
from typing import Dict, Any, Optional
import json
import structlog

from app.services.agents.base_agent import BaseAgent
from app.core.config import get_settings

logger = structlog.get_logger(__name__)

# Import LangChain only when needed
try:
    from langchain.agents import create_sql_agent
    from langchain_community.utilities import SQLDatabase
    from langchain_openai import ChatOpenAI
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    logger.warning("langchain_not_available", message="SQL agent will not work without LangChain")


class SQLAgent(BaseAgent):
    """
    Agent that generates SQL queries using LangChain SQL agent.
    Uses gpt-4o for accuracy in SQL generation.
    """
    
    def __init__(
        self,
        db_uri: str,
        cache: Optional[Any] = None
    ):
        """
        Initialize SQL agent.
        
        Args:
            db_uri: Database connection URI
            cache: Optional cache instance
        """
        super().__init__("sql_generation", cache)
        
        if not LANGCHAIN_AVAILABLE:
            raise ImportError("LangChain is required for SQL agent. Install: pip install langchain langchain-openai langchain-community")
        
        settings = get_settings()
        
        # Initialize LangChain SQL database
        self.db = SQLDatabase.from_uri(db_uri)
        
        # Create SQL agent with LangChain
        self.agent = create_sql_agent(
            llm=ChatOpenAI(
                model=settings.openai_sql_model or "gpt-4o",
                temperature=0,
                api_key=settings.openai_api_key
            ),
            db=self.db,
            agent_type="openai-tools",
            verbose=False,
            max_iterations=5,
            max_execution_time=30
        )
    
    async def process(
        self,
        query: str,
        intent: Optional[Dict[str, Any]] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generate and execute SQL query.
        
        Args:
            query: Natural language query
            intent: Extracted intent (optional, for context)
            context: Optional context
            
        Returns:
            Dictionary with SQL and results
        """
        try:
            # Build input for LangChain agent
            agent_input = {
                "input": query
            }
            
            # Add intent context if available
            if intent:
                intent_context = self._format_intent_context(intent)
                agent_input["input"] = f"{query}\n\nContext: {intent_context}"
            
            # Execute agent (LangChain handles SQL generation and execution)
            result = await self.agent.ainvoke(agent_input)
            
            # Extract SQL and results from LangChain response
            sql_query = result.get("intermediate_steps", [{}])[-1].get("sql", "") if result.get("intermediate_steps") else ""
            output = result.get("output", "")
            
            logger.info(
                "sql_generated",
                query=query[:50],
                sql_length=len(sql_query),
                has_results=bool(output)
            )
            
            return {
                "sql": sql_query,
                "results": output,
                "explanation": f"Generated SQL query for: {query[:100]}",
                "success": True
            }
            
        except Exception as e:
            logger.error("sql_generation_error", error=str(e), query=query[:50], exc_info=True)
            return {
                "sql": None,
                "results": None,
                "explanation": None,
                "success": False,
                "error": str(e)
            }
    
    def _format_intent_context(self, intent: Dict[str, Any]) -> str:
        """Format intent into context string for agent."""
        parts = []
        
        if intent.get("entities"):
            parts.append(f"Entities: {', '.join(intent['entities'])}")
        
        if intent.get("filters"):
            parts.append(f"Filters: {json.dumps(intent['filters'])}")
        
        if intent.get("aggregations"):
            parts.append(f"Aggregations: {', '.join(intent['aggregations'])}")
        
        if intent.get("time_range"):
            parts.append(f"Time Range: {intent['time_range']}")
        
        return "; ".join(parts) if parts else ""

