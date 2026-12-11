"""
Health check endpoints for system components.
"""
from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from typing import Dict, Any, Optional
import asyncio
import time
import structlog
from redis import Redis
import psutil
from datetime import datetime

from app.core.metrics import MetricsCollector
from app.models.schemas import HealthCheckResponse

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/api/health", tags=["health"])


class HealthChecker:
    """Health checker for system components."""
    
    def __init__(
        self,
        redis_client: Optional[Redis] = None,
        db_pool: Optional[Any] = None,
        mcp_clients: Optional[Dict[str, Any]] = None,
        llm_clients: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize health checker.
        
        Args:
            redis_client: Redis client instance
            db_pool: Database connection pool
            mcp_clients: Dictionary of mCP clients
            llm_clients: Dictionary of LLM clients
        """
        self.redis = redis_client
        self.db_pool = db_pool
        self.mcp_clients = mcp_clients or {}
        self.llm_clients = llm_clients or {}
    
    async def check_redis(self) -> Dict[str, Any]:
        """Check Redis connectivity."""
        try:
            start_time = time.time()
            if self.redis:
                self.redis.ping()
                latency = (time.time() - start_time) * 1000  # ms
                return {
                    "status": "healthy",
                    "latency_ms": round(latency, 2),
                    "connected": True
                }
            else:
                return {
                    "status": "unavailable",
                    "connected": False,
                    "message": "Redis client not configured"
                }
        except Exception as e:
            logger.error("health_check_redis_error", error=str(e))
            return {
                "status": "unhealthy",
                "connected": False,
                "error": str(e)
            }
    
    async def check_database(self) -> Dict[str, Any]:
        """Check database connectivity."""
        try:
            if not self.db_pool:
                return {
                    "status": "unavailable",
                    "connected": False,
                    "message": "Database pool not configured"
                }
            
            start_time = time.time()
            # Try to get a connection and execute a simple query
            async with self.db_pool.acquire() as conn:
                await conn.execute("SELECT 1")
                latency = (time.time() - start_time) * 1000  # ms
            
            # Get pool statistics
            pool_size = getattr(self.db_pool, "_size", None)
            pool_active = getattr(self.db_pool, "_used", None)
            pool_idle = pool_size - pool_active if pool_size and pool_active else None
            
            if pool_size:
                MetricsCollector.update_db_pool_metrics(
                    pool_name="default",
                    size=pool_size,
                    active=pool_active or 0,
                    idle=pool_idle or 0
                )
            
            return {
                "status": "healthy",
                "latency_ms": round(latency, 2),
                "connected": True,
                "pool_size": pool_size,
                "pool_active": pool_active,
                "pool_idle": pool_idle
            }
        except Exception as e:
            logger.error("health_check_database_error", error=str(e))
            return {
                "status": "unhealthy",
                "connected": False,
                "error": str(e)
            }
    
    async def check_mcp_servers(self) -> Dict[str, Any]:
        """Check mCP server connectivity."""
        results = {}
        
        if not self.mcp_clients:
            return {
                "status": "unavailable",
                "message": "No mCP clients configured",
                "servers": {}
            }
        
        for server_name, client in self.mcp_clients.items():
            try:
                start_time = time.time()
                # Attempt to ping or check connection
                # This depends on your mCP client implementation
                if hasattr(client, "ping"):
                    await client.ping()
                elif hasattr(client, "health_check"):
                    await client.health_check()
                else:
                    # Assume connected if client exists
                    pass
                
                latency = (time.time() - start_time) * 1000
                results[server_name] = {
                    "status": "healthy",
                    "latency_ms": round(latency, 2),
                    "connected": True
                }
            except Exception as e:
                logger.error("health_check_mcp_error", server=server_name, error=str(e))
                results[server_name] = {
                    "status": "unhealthy",
                    "connected": False,
                    "error": str(e)
                }
        
        overall_status = "healthy" if all(
            r.get("status") == "healthy" for r in results.values()
        ) else "unhealthy"
        
        return {
            "status": overall_status,
            "servers": results
        }
    
    async def check_llm_apis(self) -> Dict[str, Any]:
        """Check LLM API availability."""
        results = {}
        
        if not self.llm_clients:
            return {
                "status": "unavailable",
                "message": "No LLM clients configured",
                "providers": {}
            }
        
        for provider_name, client in self.llm_clients.items():
            try:
                start_time = time.time()
                # Attempt a simple API call or health check
                if hasattr(client, "health_check"):
                    await client.health_check()
                else:
                    # For OpenAI, Anthropic, etc., we might need to check differently
                    # This is a placeholder - implement based on your LLM client
                    pass
                
                latency = (time.time() - start_time) * 1000
                results[provider_name] = {
                    "status": "healthy",
                    "latency_ms": round(latency, 2),
                    "available": True
                }
            except Exception as e:
                logger.error("health_check_llm_error", provider=provider_name, error=str(e))
                results[provider_name] = {
                    "status": "unhealthy",
                    "available": False,
                    "error": str(e)
                }
        
        overall_status = "healthy" if all(
            r.get("status") == "healthy" for r in results.values()
        ) else "unhealthy"
        
        return {
            "status": overall_status,
            "providers": results
        }
    
    async def check_system_resources(self) -> Dict[str, Any]:
        """Check system resource usage."""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=0.1)
            MetricsCollector.update_cpu_usage(cpu_percent)
            
            # Memory usage
            memory = psutil.virtual_memory()
            MetricsCollector.update_memory_usage("rss", memory.used)
            MetricsCollector.update_memory_usage("available", memory.available)
            
            return {
                "status": "healthy",
                "cpu_percent": round(cpu_percent, 2),
                "memory": {
                    "total_bytes": memory.total,
                    "used_bytes": memory.used,
                    "available_bytes": memory.available,
                    "percent": memory.percent
                }
            }
        except Exception as e:
            logger.error("health_check_system_resources_error", error=str(e))
            return {
                "status": "unhealthy",
                "error": str(e)
            }
    
    async def check_all(self) -> Dict[str, Any]:
        """Check all components."""
        checks = await asyncio.gather(
            self.check_redis(),
            self.check_database(),
            self.check_mcp_servers(),
            self.check_llm_apis(),
            self.check_system_resources(),
            return_exceptions=True
        )
        
        redis_health, db_health, mcp_health, llm_health, system_health = checks
        
        # Determine overall status
        all_healthy = all(
            isinstance(check, dict) and check.get("status") in ("healthy", "unavailable")
            for check in checks
        )
        
        overall_status = "healthy" if all_healthy else "degraded"
        
        return {
            "status": overall_status,
            "timestamp": time.time(),
            "components": {
                "redis": redis_health if isinstance(redis_health, dict) else {"status": "error", "error": str(redis_health)},
                "database": db_health if isinstance(db_health, dict) else {"status": "error", "error": str(db_health)},
                "mcp_servers": mcp_health if isinstance(mcp_health, dict) else {"status": "error", "error": str(mcp_health)},
                "llm_apis": llm_health if isinstance(llm_health, dict) else {"status": "error", "error": str(llm_health)},
                "system_resources": system_health if isinstance(system_health, dict) else {"status": "error", "error": str(system_health)},
            }
        }


# Global health checker instance (to be initialized in main.py)
health_checker: Optional[HealthChecker] = None


def init_health_checker(
    redis_client: Optional[Redis] = None,
    db_pool: Optional[Any] = None,
    mcp_clients: Optional[Dict[str, Any]] = None,
    llm_clients: Optional[Dict[str, Any]] = None
):
    """Initialize global health checker."""
    global health_checker
    health_checker = HealthChecker(
        redis_client=redis_client,
        db_pool=db_pool,
        mcp_clients=mcp_clients,
        llm_clients=llm_clients
    )


@router.get("", response_model=HealthCheckResponse)
async def health_check():
    """Basic health check endpoint."""
    if not health_checker:
        return HealthCheckResponse(
            status="unavailable",
            components={"error": {"message": "Health checker not initialized"}},
            timestamp=datetime.now(),
            version="2.0.0"
        )
    
    health_status = await health_checker.check_all()
    
    return HealthCheckResponse(
        status=health_status["status"],
        components=health_status.get("components", {}),
        timestamp=datetime.fromtimestamp(health_status.get("timestamp", time.time())),
        version="2.0.0"
    )


@router.get("/liveness")
async def liveness():
    """Liveness probe - simple check if service is running."""
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"status": "alive"}
    )


@router.get("/readiness")
async def readiness():
    """Readiness probe - check if service is ready to accept requests."""
    if not health_checker:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "not_ready"}
        )
    
    # Check critical components
    redis_health = await health_checker.check_redis()
    db_health = await health_checker.check_database()
    
    ready = (
        redis_health.get("status") in ("healthy", "unavailable") and
        db_health.get("status") in ("healthy", "unavailable")
    )
    
    http_status = status.HTTP_200_OK if ready else status.HTTP_503_SERVICE_UNAVAILABLE
    
    return JSONResponse(
        status_code=http_status,
        content={
            "status": "ready" if ready else "not_ready",
            "components": {
                "redis": redis_health.get("status"),
                "database": db_health.get("status")
            }
        }
    )

