"""
LLM cost tracking and estimation utilities.
"""
from typing import Dict, Any
from datetime import datetime, timedelta
import structlog

from app.core.metrics import (
    llm_tokens_used,
    cache_hits,
    cache_misses
)

logger = structlog.get_logger(__name__)

# OpenAI pricing (as of 2024, update as needed)
PRICING = {
    "gpt-4o": {
        "prompt": 2.50 / 1_000_000,  # $2.50 per 1M tokens
        "completion": 10.00 / 1_000_000  # $10.00 per 1M tokens
    },
    "gpt-4o-mini": {
        "prompt": 0.15 / 1_000_000,  # $0.15 per 1M tokens
        "completion": 0.60 / 1_000_000  # $0.60 per 1M tokens
    },
    "text-embedding-3-small": {
        "prompt": 0.02 / 1_000_000,  # $0.02 per 1M tokens
        "completion": 0.0
    }
}


def calculate_token_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    """
    Calculate cost for token usage.
    
    Args:
        model: Model name
        prompt_tokens: Number of prompt tokens
        completion_tokens: Number of completion tokens
        
    Returns:
        Cost in USD
    """
    if model not in PRICING:
        logger.warning("unknown_model_pricing", model=model)
        return 0.0
    
    pricing = PRICING[model]
    prompt_cost = prompt_tokens * pricing["prompt"]
    completion_cost = completion_tokens * pricing["completion"]
    
    return prompt_cost + completion_cost


def get_daily_token_usage() -> Dict[str, int]:
    """
    Get daily token usage from metrics.
    
    Returns:
        Dictionary with token counts by model and type
    """
    # This is a simplified version - in production, you'd query Prometheus
    # or store this in a time-series database
    return {
        "gpt-4o": {
            "prompt": 0,
            "completion": 0
        },
        "gpt-4o-mini": {
            "prompt": 0,
            "completion": 0
        }
    }


def get_daily_cost() -> float:
    """
    Estimate daily cost based on metrics.
    
    Returns:
        Estimated daily cost in USD
    """
    # Simplified - would query actual metrics in production
    return 0.0


def get_monthly_cost_estimate() -> float:
    """
    Estimate monthly cost based on daily average.
    
    Returns:
        Estimated monthly cost in USD
    """
    daily = get_daily_cost()
    return daily * 30


def get_cache_hit_rate() -> float:
    """
    Calculate cache hit rate.
    
    Returns:
        Cache hit rate as float (0.0 to 1.0)
    """
    # Simplified - would query actual metrics
    # In production, query Prometheus:
    # cache_hits / (cache_hits + cache_misses)
    return 0.0


def get_cache_savings() -> float:
    """
    Estimate cost savings from caching.
    
    Returns:
        Estimated daily savings in USD
    """
    hit_rate = get_cache_hit_rate()
    daily_cost = get_daily_cost()
    
    # Savings = cost that would have been spent without cache
    # If 70% cache hit rate, we saved 70% of potential costs
    return daily_cost * hit_rate / (1 - hit_rate) if hit_rate < 1.0 else 0.0


def get_llm_cost_estimate() -> Dict[str, Any]:
    """
    Get comprehensive LLM cost and usage information.
    
    Returns:
        Dictionary with cost metrics compatible with LLMCostMetrics schema
    """
    daily_tokens = get_daily_token_usage()
    daily_cost = get_daily_cost()
    monthly_estimate = get_monthly_cost_estimate()
    cache_hit_rate = get_cache_hit_rate()
    cache_savings = get_cache_savings()
    
    # Calculate total tokens and queries for metrics
    total_tokens = sum(
        sum(model_tokens.values()) if isinstance(model_tokens, dict) else 0
        for model_tokens in daily_tokens.values()
    )
    
    # Estimate queries (simplified - would come from actual metrics)
    queries_today = 0  # TODO: Get from metrics
    avg_tokens = total_tokens / queries_today if queries_today > 0 else 0.0
    
    return {
        "daily_tokens": daily_tokens,
        "daily_cost": round(daily_cost, 4),
        "monthly_estimate": round(monthly_estimate, 2),
        "cache_hit_rate": round(cache_hit_rate, 2),
        "cost_savings": round(cache_savings, 4),
        "queries_today": queries_today,
        "avg_tokens_per_query": round(avg_tokens, 2),
        "pricing_info": PRICING,
        "last_updated": datetime.now().isoformat()
    }

