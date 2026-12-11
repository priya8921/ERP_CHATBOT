"""
Classification Agent - Lightweight query classification using gpt-4o-mini.
"""
from typing import Dict, Any, Optional
import structlog
from openai import AsyncOpenAI

from app.services.agents.base_agent import BaseAgent
from app.core.config import get_settings

logger = structlog.get_logger(__name__)


class ClassificationAgent(BaseAgent):
    """
    Agent that classifies queries into types.
    Uses gpt-4o-mini for cost efficiency.
    """
    
    def __init__(
        self,
        openai_client: Optional[AsyncOpenAI] = None,
        cache: Optional[Any] = None
    ):
        """
        Initialize classification agent.
        
        Args:
            openai_client: OpenAI client instance
            cache: Optional cache instance
        """
        super().__init__("classification", cache)
        settings = get_settings()
        self.client = openai_client or AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = "gpt-4o-mini"  # Cheap and fast for classification
    
    async def process(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Classify query into type.
        
        Args:
            query: User query
            context: Optional context
            
        Returns:
            Query type (spend_analysis, supplier_performance, etc.)
        """
        # Minimal system prompt for cost efficiency
        system_prompt = "Classify query type. Respond with ONE word: spend_analysis|supplier_performance|contract_management|invoice_analysis|order_tracking|product_analysis|forecasting|general"
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": query}
                ],
                max_tokens=10,  # Minimal tokens
                temperature=0,  # Deterministic for better caching
            )
            
            query_type = response.choices[0].message.content.strip().lower()
            
            # Validate and normalize
            valid_types = [
                "spend_analysis", "supplier_performance", "contract_management",
                "invoice_analysis", "order_tracking", "product_analysis",
                "forecasting", "general"
            ]
            
            if query_type not in valid_types:
                logger.warning("invalid_classification", query_type=query_type, query=query[:50])
                # Fallback to keyword-based classification
                return self._fallback_classify(query)
            
            logger.info("query_classified", query_type=query_type, query=query[:50])
            return query_type
            
        except Exception as e:
            logger.error("classification_error", error=str(e), query=query[:50], exc_info=True)
            # Fallback to keyword-based
            return self._fallback_classify(query)
    
    def _fallback_classify(self, query: str) -> str:
        """Fallback keyword-based classification."""
        query_lower = query.lower()
        
        if any(word in query_lower for word in ["spend", "spending", "cost", "total", "amount", "budget"]):
            return "spend_analysis"
        elif any(word in query_lower for word in ["supplier", "vendor", "rating", "delivery"]):
            return "supplier_performance"
        elif any(word in query_lower for word in ["contract", "agreement", "expire", "expiring"]):
            return "contract_management"
        elif any(word in query_lower for word in ["invoice", "payment", "paid", "overdue"]):
            return "invoice_analysis"
        elif any(word in query_lower for word in ["order", "po", "purchase"]):
            return "order_tracking"
        elif any(word in query_lower for word in ["product", "item", "price"]):
            return "product_analysis"
        elif any(word in query_lower for word in ["forecast", "predict", "trend"]):
            return "forecasting"
        else:
            return "general"
