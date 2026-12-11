"""
Response Formatting Agent - Formats SQL results into natural language using gpt-4o-mini.
"""
from typing import Dict, Any, List, Optional
import structlog
from openai import AsyncOpenAI

from app.services.agents.base_agent import BaseAgent
from app.core.config import get_settings

logger = structlog.get_logger(__name__)


class FormattingAgent(BaseAgent):
    """
    Agent that formats SQL results into natural language.
    Uses gpt-4o-mini for cost efficiency.
    """
    
    def __init__(
        self,
        openai_client: Optional[AsyncOpenAI] = None,
        cache: Optional[Any] = None
    ):
        """
        Initialize formatting agent.
        
        Args:
            openai_client: OpenAI client instance
            cache: Optional cache instance
        """
        super().__init__("formatting", cache)
        settings = get_settings()
        self.client = openai_client or AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_format_model or "gpt-4o-mini"  # Cheap for formatting
    
    async def process(
        self,
        query: str,
        sql_results: Any,
        sql_query: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Format SQL results into natural language.
        
        Args:
            query: Original user query
            sql_results: SQL query results (string or list of dicts)
            sql_query: SQL query that was executed (optional)
            context: Optional context
            
        Returns:
            Formatted natural language response
        """
        # Convert results to readable format
        if isinstance(sql_results, list):
            results_text = self._format_results_list(sql_results)
        elif isinstance(sql_results, str):
            results_text = sql_results
        else:
            results_text = str(sql_results)
        
        # Limit results for LLM context (keep it short)
        if len(results_text) > 2000:
            results_text = results_text[:2000] + "\n... (truncated)"
        
        # Minimal system prompt
        system_prompt = "Format SQL results into natural language. Be concise and professional. Use markdown for formatting."
        
        user_prompt = f"""Query: "{query}"

Results:
{results_text}

Format this into a clear, professional response."""
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=500,  # Limit output
                temperature=0.3  # Slight creativity for better formatting
            )
            
            formatted = response.choices[0].message.content
            
            logger.info("response_formatted", query=query[:50], response_length=len(formatted))
            return formatted
            
        except Exception as e:
            logger.error("formatting_error", error=str(e), query=query[:50], exc_info=True)
            # Fallback to simple formatting
            return self._format_fallback(query, sql_results)
    
    def _format_results_list(self, results: List[Dict[str, Any]]) -> str:
        """Format list of results into text."""
        if not results:
            return "No results found."
        
        # Show first 20 results
        display_results = results[:20]
        lines = []
        
        for i, row in enumerate(display_results, 1):
            line = f"{i}. " + " | ".join([f"{k}: {v}" for k, v in row.items()])
            lines.append(line)
        
        if len(results) > 20:
            lines.append(f"\n... and {len(results) - 20} more results")
        
        return "\n".join(lines)
    
    def _format_fallback(self, query: str, results: Any) -> str:
        """Fallback formatting if LLM fails."""
        if isinstance(results, list):
            if not results:
                return f"No results found for: {query}"
            
            response = f"**Results for:** {query}\n\n"
            for i, row in enumerate(results[:10], 1):
                response += f"{i}. " + " | ".join([f"{k}: {v}" for k, v in row.items()]) + "\n"
            
            if len(results) > 10:
                response += f"\n*...and {len(results) - 10} more results*"
            
            return response
        else:
            return f"**Results for:** {query}\n\n{str(results)}"

