"""
Scheduled tasks for background processing.
Runs daily at 12:00 AM to calculate and cache dashboard metrics.
"""
import asyncio
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import structlog
from redis.asyncio import Redis
import json

from app.services.metrics_calculator import MetricsCalculator
from app.core.config import CacheConfig, get_settings

logger = structlog.get_logger(__name__)


class ScheduledTaskService:
    """Service for running scheduled background tasks."""
    
    def __init__(
        self,
        db_pool,
        redis_client: Optional[Redis] = None
    ):
        """
        Initialize scheduled task service.
        
        Args:
            db_pool: Database connection pool
            redis_client: Redis client for caching
        """
        self.db_pool = db_pool
        self.redis = redis_client
        self.metrics_calculator = MetricsCalculator(db_pool)
        self._running = False
        self._task: Optional[asyncio.Task] = None
    
    async def calculate_dashboard_metrics(self) -> Dict[str, Any]:
        """
        Calculate dashboard metrics for the configured dashboard year and cache in Redis.
        
        Returns:
            Dictionary with calculated metrics
        """
        try:
            # Same year the /api/dashboard/metrics endpoint reads
            year = get_settings().dashboard_year
            
            logger.info("calculating_dashboard_metrics", year=year)
            
            # Calculate all metrics for the year
            metrics = await self.metrics_calculator.calculate_all_metrics_year(year)
            
            # Cache in Redis if available
            if self.redis:
                try:
                    year_key = f"{year}"
                    
                    # Store each metric separately with TTL of 1 year
                    ttl_seconds = 365 * 24 * 60 * 60  # 1 year
                    
                    await self.redis.setex(
                        f"dashboard:total_spend:{year_key}",
                        ttl_seconds,
                        json.dumps(metrics["total_spend"])
                    )
                    await self.redis.setex(
                        f"dashboard:total_savings:{year_key}",
                        ttl_seconds,
                        json.dumps(metrics["total_savings"])
                    )
                    await self.redis.setex(
                        f"dashboard:total_sales:{year_key}",
                        ttl_seconds,
                        json.dumps(metrics["total_sales"])
                    )
                    
                    # Store complete metrics object
                    await self.redis.setex(
                        f"dashboard:metrics:{year_key}",
                        ttl_seconds,
                        json.dumps(metrics)
                    )
                    
                    logger.info("dashboard_metrics_cached", year_key=year_key)
                except Exception as e:
                    logger.warning("dashboard_metrics_cache_error", error=str(e))
            
            return metrics
            
        except Exception as e:
            logger.error("calculate_dashboard_metrics_error", error=str(e), exc_info=True)
            return {
                "total_spend": 0.0,
                "total_savings": 0.0,
                "total_sales": 0.0,
                "year": datetime.now().year,
                "last_updated": datetime.now().isoformat(),
                "error": str(e)
            }
    
    def _get_next_midnight(self) -> datetime:
        """
        Get next midnight (12:00 AM) in server local timezone.
        
        Returns:
            Next midnight datetime
        """
        now = datetime.now()
        # Calculate next midnight
        next_midnight = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        return next_midnight
    
    async def _daily_task_loop(self):
        """Background task loop that runs daily at midnight."""
        logger.info("scheduled_task_service_started")
        
        # Run immediately on startup
        await self.calculate_dashboard_metrics()
        
        while self._running:
            try:
                # Calculate next midnight
                next_midnight = self._get_next_midnight()
                wait_seconds = (next_midnight - datetime.now()).total_seconds()
                
                logger.info(
                    "scheduled_task_waiting",
                    next_run=next_midnight.isoformat(),
                    wait_seconds=wait_seconds
                )
                
                # Wait until next midnight
                await asyncio.sleep(wait_seconds)
                
                # Calculate and cache metrics
                await self.calculate_dashboard_metrics()
                
            except asyncio.CancelledError:
                logger.info("scheduled_task_cancelled")
                break
            except Exception as e:
                logger.error("scheduled_task_error", error=str(e), exc_info=True)
                # Wait 1 hour before retrying on error
                await asyncio.sleep(3600)
    
    async def start(self):
        """Start the scheduled task service."""
        if self._running:
            logger.warning("scheduled_task_already_running")
            return
        
        self._running = True
        self._task = asyncio.create_task(self._daily_task_loop())
        logger.info("scheduled_task_service_started")
    
    async def stop(self):
        """Stop the scheduled task service."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("scheduled_task_service_stopped")

