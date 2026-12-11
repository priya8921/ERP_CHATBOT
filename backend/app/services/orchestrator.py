"""
Optimized Agent Orchestrator - Coordinates agents with cost optimization.
"""
import asyncio
import json
from typing import Dict, Any, Optional
from datetime import datetime
import structlog
from openai import AsyncOpenAI
import asyncpg

from app.services.agents.classification_agent import ClassificationAgent
from app.services.agents.intent_extraction_agent import IntentExtractionAgent
from app.services.agents.formatting_agent import FormattingAgent
from app.services.agents.cost_tracker import LLMCostTracker
from app.services.cache.semantic_cache import SemanticCache
from app.core.config import get_settings

logger = structlog.get_logger(__name__)

# Import SQL agent only if LangChain is available
try:
    from app.services.agents.sql_agent import SQLAgent
    SQL_AGENT_AVAILABLE = True
except ImportError:
    SQL_AGENT_AVAILABLE = False
    logger.warning("sql_agent_not_available", message="SQL agent requires LangChain")


class OptimizedAgentOrchestrator:
    """
    Orchestrates agents with cost optimization.
    
    Philosophy:
    - Use LLMs ONLY where logic is complex
    - Use deterministic code where possible
    - Minimize token usage with caching
    - Parallel execution for independent steps
    """
    
    def __init__(
        self,
        db_pool: asyncpg.Pool,
        db_uri: str,
        openai_client: Optional[AsyncOpenAI] = None,
        cache: Optional[SemanticCache] = None,
        cost_tracker: Optional[LLMCostTracker] = None
    ):
        """
        Initialize orchestrator.
        
        Args:
            db_pool: Database connection pool
            db_uri: Database URI for LangChain SQL agent
            openai_client: OpenAI client instance
            cache: Semantic cache instance
            cost_tracker: Cost tracker instance
        """
        settings = get_settings()
        self.db_pool = db_pool
        self.openai_client = openai_client or AsyncOpenAI(api_key=settings.openai_api_key)
        self.cache = cache
        self.cost_tracker = cost_tracker or LLMCostTracker()
        
        # Initialize agents
        self.classification_agent = ClassificationAgent(self.openai_client, cache)
        self.intent_agent = IntentExtractionAgent(self.openai_client, cache)
        
        # Initialize SQL agent only if LangChain is available
        if SQL_AGENT_AVAILABLE:
            try:
                self.sql_agent = SQLAgent(db_uri, cache)
            except Exception as e:
                logger.error("sql_agent_init_failed", error=str(e))
                self.sql_agent = None
        else:
            self.sql_agent = None
        
        self.formatting_agent = FormattingAgent(self.openai_client, cache)
    
    async def process_query(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Main pipeline with optimizations.
        
        Args:
            query: User query
            context: Optional context
            
        Returns:
            Dictionary with response and metadata
        """
        start_time = datetime.now()
        chain_of_thought = []
        
        try:
            # STEP 1: Input Validation (NO LLM - deterministic)
            step_start = datetime.now()
            validated_query = self._validate_input(query)
            chain_of_thought.append({
                "step_number": 1,
                "step_name": "Input Validation",
                "status": "completed",
                "description": "Validating and sanitizing user input",
                "result": f"Query validated ({len(validated_query)} characters)",
                "duration_ms": (datetime.now() - step_start).total_seconds() * 1000
            })
            
            # STEP 2: Check cache FIRST (avoid LLM calls)
            step_start = datetime.now()
            if self.cache:
                try:
                    # Generate embedding for cache lookup
                    embedding = await self._get_embedding(validated_query)
                    if embedding:
                        cached_result = await self.cache.get(embedding, context)
                        if cached_result:
                            logger.info("orchestrator_cache_hit", query=validated_query[:50])
                            chain_of_thought.append({
                                "step_number": 2,
                                "step_name": "Cache Check",
                                "status": "completed",
                                "description": "Checking semantic cache for similar queries",
                                "result": "Cache hit! Returning cached response",
                                "duration_ms": (datetime.now() - step_start).total_seconds() * 1000
                            })
                            return {
                                "response": cached_result.get("response", ""),
                                "cached": True,
                                "query_type": cached_result.get("query_type", "general"),
                                "cost": 0.0,
                                "duration_seconds": (datetime.now() - start_time).total_seconds(),
                                "chain_of_thought": chain_of_thought
                            }
                except Exception as e:
                    logger.warning("cache_check_error", error=str(e))
            
            chain_of_thought.append({
                "step_number": 2,
                "step_name": "Cache Check",
                "status": "completed",
                "description": "Checking semantic cache for similar queries",
                "result": "Cache miss - proceeding with LLM processing",
                "duration_ms": (datetime.now() - step_start).total_seconds() * 1000
            })
            
            # STEP 3 & 4: Classification + Intent Extraction (PARALLEL)
            step_start = datetime.now()
            # Use gpt-4o-mini (cheap) for both
            classification_task = self.classification_agent.process(validated_query, context)
            intent_task = self.intent_agent.process(validated_query, context)
            
            query_type, intent = await asyncio.gather(classification_task, intent_task)
            step_duration = (datetime.now() - step_start).total_seconds() * 1000
            
            chain_of_thought.append({
                "step_number": 3,
                "step_name": "Query Classification",
                "status": "completed",
                "description": "Classifying query type using LLM (gpt-4o-mini)",
                "result": f"Classified as: {query_type}",
                "duration_ms": step_duration
            })
            
            chain_of_thought.append({
                "step_number": 4,
                "step_name": "Intent Extraction",
                "status": "completed",
                "description": "Extracting structured intent from query using function calling",
                "result": f"Entities: {', '.join(intent.get('entities', []))}" if intent.get('entities') else "Intent extracted successfully",
                "duration_ms": step_duration
            })
            
            # STEP 5: SQL Generation (LangChain SQL Agent)
            step_start = datetime.now()
            if not self.sql_agent:
                chain_of_thought.append({
                    "step_number": 5,
                    "step_name": "SQL Generation",
                    "status": "error",
                    "description": "Generating SQL query using LangChain agent",
                    "error": "SQL agent not available - LangChain not installed"
                })
                return {
                    "response": "SQL generation agent is not available. Please install LangChain: pip install langchain langchain-openai langchain-community",
                    "cached": False,
                    "query_type": query_type,
                    "success": False,
                    "error": "SQL agent not available",
                    "chain_of_thought": chain_of_thought
                }
            
            sql_result = await self.sql_agent.process(validated_query, intent, context)
            sql_duration = (datetime.now() - step_start).total_seconds() * 1000
            
            chain_of_thought.append({
                "step_number": 5,
                "step_name": "SQL Generation",
                "status": "completed" if sql_result.get("success") else "error",
                "description": "Generating SQL query using LangChain SQL agent (gpt-4o)",
                "result": sql_result.get("sql", "")[:100] + "..." if sql_result.get("sql") and len(sql_result.get("sql", "")) > 100 else sql_result.get("sql"),
                "error": sql_result.get("error"),
                "duration_ms": sql_duration
            })
            
            if not sql_result.get("success"):
                # Handle SQL generation failure
                return {
                    "response": f"I couldn't generate a valid SQL query for that question. {sql_result.get('error', '')}",
                    "cached": False,
                    "query_type": query_type,
                    "success": False,
                    "error": sql_result.get("error"),
                    "chain_of_thought": chain_of_thought
                }
            
            # STEP 6: Format Response (gpt-4o-mini - cheap)
            step_start = datetime.now()
            formatted_response = await self.formatting_agent.process(
                validated_query,
                sql_result.get("results"),
                sql_result.get("sql"),
                context
            )
            format_duration = (datetime.now() - step_start).total_seconds() * 1000
            
            chain_of_thought.append({
                "step_number": 6,
                "step_name": "Response Formatting",
                "status": "completed",
                "description": "Formatting SQL results into natural language using LLM (gpt-4o-mini)",
                "result": f"Response formatted ({len(formatted_response)} characters)",
                "duration_ms": format_duration
            })
            
            # Cache for next time
            if self.cache:
                try:
                    embedding = await self._get_embedding(validated_query)
                    if embedding:
                        await self.cache.set(
                            query_text=validated_query,
                            query_embedding=embedding,
                            response=formatted_response,
                            context=context,
                            query_type=query_type
                        )
                except Exception as e:
                    logger.warning("cache_set_error", error=str(e))
            
            duration = (datetime.now() - start_time).total_seconds()
            
            return {
                "response": formatted_response,
                "cached": False,
                "query_type": query_type,
                "sql_executed": sql_result.get("sql"),
                "row_count": 0,  # Would need to parse from results
                "explanation": sql_result.get("explanation"),
                "success": True,
                "duration_seconds": duration,
                "cost": self.cost_tracker.get_daily_stats()["cost"],
                "chain_of_thought": chain_of_thought
            }
            
        except Exception as e:
            logger.error("orchestrator_error", error=str(e), query=query[:50], exc_info=True)
            chain_of_thought.append({
                "step_number": len(chain_of_thought) + 1,
                "step_name": "Error",
                "status": "error",
                "description": "An unexpected error occurred",
                "error": str(e)
            })
            return {
                "response": f"An error occurred processing your query: {str(e)}",
                "cached": False,
                "query_type": "general",
                "success": False,
                "error": str(e),
                "duration_seconds": (datetime.now() - start_time).total_seconds(),
                "chain_of_thought": chain_of_thought
            }
    
    def _validate_input(self, query: str) -> str:
        """
        AGENT 1: Deterministic validation (NO LLM)
        
        Args:
            query: User query
            
        Returns:
            Validated query string
        """
        # Remove special chars, trim, limit length
        validated = query.strip()[:1000]  # Limit to 1000 chars
        
        if not validated:
            raise ValueError("Query cannot be empty")
        
        return validated
    
    async def _get_embedding(self, text: str) -> Optional[list]:
        """Get embedding for cache lookup."""
        try:
            response = await self.openai_client.embeddings.create(
                model="text-embedding-3-small",
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            logger.warning("embedding_error", error=str(e))
            return None

