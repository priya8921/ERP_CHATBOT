"""
Metrics endpoint for Prometheus and cost tracking.
"""
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from app.core.metrics import get_metrics
from app.core.cost_tracker import get_llm_cost_estimate
from app.models.schemas import LLMCostMetrics
from app.api.middleware.permissions import require_permission

router = APIRouter(prefix="/api", tags=["metrics"])


@router.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    metrics_data = get_metrics()
    return Response(content=metrics_data, media_type="text/plain")


@router.get("/metrics/llm-costs", response_model=LLMCostMetrics)
async def get_llm_costs(
    user: dict = Depends(require_permission("view_metrics"))
):
    """
    Get LLM usage and cost estimates.
    
    Returns:
        LLMCostMetrics with cost metrics, token usage, and cache performance
    """
    cost_data = get_llm_cost_estimate()
    
    # Convert to LLMCostMetrics schema
    return LLMCostMetrics(
        daily_tokens=cost_data["daily_tokens"],
        daily_cost=cost_data["daily_cost"],
        monthly_estimate=cost_data["monthly_estimate"],
        cache_hit_rate=cost_data["cache_hit_rate"],
        cost_savings=cost_data["cost_savings"],
        queries_today=cost_data.get("queries_today"),
        avg_tokens_per_query=cost_data.get("avg_tokens_per_query")
    )

