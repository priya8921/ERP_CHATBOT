"""
Intent Extraction Agent - Extracts structured intent using gpt-4o-mini with function calling.
"""
from typing import Dict, Any, Optional
import json
import structlog
from openai import AsyncOpenAI

from app.services.agents.base_agent import BaseAgent
from app.core.config import get_settings

logger = structlog.get_logger(__name__)


class IntentExtractionAgent(BaseAgent):
    """
    Agent that extracts structured intent from queries.
    Uses gpt-4o-mini with function calling for structured output.
    """
    
    def __init__(
        self,
        openai_client: Optional[AsyncOpenAI] = None,
        cache: Optional[Any] = None
    ):
        """
        Initialize intent extraction agent.
        
        Args:
            openai_client: OpenAI client instance
            cache: Optional cache instance
        """
        super().__init__("intent_extraction", cache)
        settings = get_settings()
        self.client = openai_client or AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = "gpt-4o-mini"  # Cheap for intent extraction
    
    async def process(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Extract structured intent from query.
        
        Args:
            query: User query
            context: Optional context
            
        Returns:
            Structured intent dictionary
        """
        tools = [{
            "type": "function",
            "function": {
                "name": "extract_query_intent",
                "description": "Extract structured intent from procurement query",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "entities": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Entities mentioned (supplier, product, department, etc.)"
                        },
                        "filters": {
                            "type": "object",
                            "description": "Filters to apply (price, date, status, etc.)",
                            "additionalProperties": True
                        },
                        "aggregations": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Aggregations needed (sum, avg, count, etc.)"
                        },
                        "time_range": {
                            "type": "object",
                            "properties": {
                                "start": {"type": "string", "description": "Start date"},
                                "end": {"type": "string", "description": "End date"},
                                "period": {"type": "string", "description": "Period (this_year, last_quarter, etc.)"}
                            }
                        },
                        "group_by": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Group by fields (department, supplier, category, etc.)"
                        }
                    },
                    "required": ["entities"]
                }
            }
        }]
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "Extract structured intent from procurement queries. Return JSON only."
                    },
                    {
                        "role": "user",
                        "content": query
                    }
                ],
                tools=tools,
                tool_choice={"type": "function", "function": {"name": "extract_query_intent"}},
                max_tokens=200,  # Limit output
                temperature=0  # Deterministic
            )
            
            # Parse function call result
            tool_call = response.choices[0].message.tool_calls[0]
            intent_data = json.loads(tool_call.function.arguments)
            
            logger.info("intent_extracted", query=query[:50], entities=intent_data.get("entities", []))
            return intent_data
            
        except Exception as e:
            logger.error("intent_extraction_error", error=str(e), query=query[:50], exc_info=True)
            # Return minimal intent
            return {
                "entities": [],
                "filters": {},
                "aggregations": [],
                "time_range": None,
                "group_by": []
            }

