"""
LLM Cost Tracker - Tracks token usage and costs in real-time.
"""
from typing import Dict, Any, Optional
from datetime import datetime, date
from collections import defaultdict
import structlog

from app.core.metrics import MetricsCollector, llm_cost_usd

logger = structlog.get_logger(__name__)

# OpenAI pricing (as of 2024)
PRICING = {
    "gpt-4o": {
        "input": 2.50 / 1_000_000,   # $2.50 per 1M input tokens
        "output": 10.00 / 1_000_000  # $10.00 per 1M output tokens
    },
    "gpt-4o-mini": {
        "input": 0.15 / 1_000_000,   # $0.15 per 1M input tokens
        "output": 0.60 / 1_000_000  # $0.60 per 1M output tokens
    },
    "text-embedding-3-small": {
        "input": 0.02 / 1_000_000,  # $0.02 per 1M tokens
        "output": 0.0
    }
}


class LLMCostTracker:
    """
    Tracks LLM costs in real-time with daily budgets and alerts.
    """
    
    def __init__(self, daily_budget: float = 10.0):
        """
        Initialize cost tracker.
        
        Args:
            daily_budget: Daily budget limit in USD
        """
        self.daily_budget = daily_budget
        self.daily_usage: Dict[date, float] = defaultdict(float)
        self.daily_tokens: Dict[date, Dict[str, int]] = defaultdict(lambda: {"input": 0, "output": 0})
        self.daily_queries: Dict[date, int] = defaultdict(int)
    
    def record_usage(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
        operation: str = "unknown"
    ):
        """
        Record token usage and calculate cost.
        
        Args:
            model: Model name
            input_tokens: Input token count
            output_tokens: Output token count
            operation: Operation type (classification, sql_generation, etc.)
        """
        if model not in PRICING:
            logger.warning("unknown_model_pricing", model=model)
            return
        
        pricing = PRICING[model]
        cost = (
            input_tokens * pricing["input"] +
            output_tokens * pricing["output"]
        )
        
        today = date.today()
        self.daily_usage[today] += cost
        self.daily_tokens[today]["input"] += input_tokens
        self.daily_tokens[today]["output"] += output_tokens
        self.daily_queries[today] += 1
        
        # Record in Prometheus
        MetricsCollector.record_llm_cost(
            provider="openai",
            model=model,
            cost_usd=cost
        )
        
        # Check budget
        if self.daily_usage[today] > self.daily_budget:
            logger.warning(
                "daily_budget_exceeded",
                daily_usage=self.daily_usage[today],
                budget=self.daily_budget,
                date=today.isoformat()
            )
            # Could send alert here
        
        logger.info(
            "cost_recorded",
            model=model,
            operation=operation,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost=round(cost, 6),
            daily_total=round(self.daily_usage[today], 4)
        )
    
    def get_daily_stats(self, target_date: Optional[date] = None) -> Dict[str, Any]:
        """
        Get daily statistics.
        
        Args:
            target_date: Date to get stats for (defaults to today)
            
        Returns:
            Dictionary with daily stats
        """
        if target_date is None:
            target_date = date.today()
        
        return {
            "date": target_date.isoformat(),
            "cost": round(self.daily_usage.get(target_date, 0.0), 4),
            "tokens": self.daily_tokens.get(target_date, {"input": 0, "output": 0}),
            "queries": self.daily_queries.get(target_date, 0),
            "avg_cost_per_query": round(
                self.daily_usage.get(target_date, 0.0) / max(self.daily_queries.get(target_date, 1), 1),
                6
            )
        }
    
    def get_monthly_estimate(self) -> float:
        """
        Estimate monthly cost based on daily average.
        
        Returns:
            Estimated monthly cost in USD
        """
        if not self.daily_usage:
            return 0.0
        
        avg_daily = sum(self.daily_usage.values()) / len(self.daily_usage)
        return round(avg_daily * 30, 2)

