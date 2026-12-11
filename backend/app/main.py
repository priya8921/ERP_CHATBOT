"""
Main FastAPI application with all integrations.
"""
import os
import uuid
from contextlib import asynccontextmanager

import asyncpg
import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from redis.asyncio import Redis

from app.core.logging_config import configure_logging, set_correlation_id
from app.core.config import CacheConfig, get_settings
from app.api.middleware.error_handler import setup_error_handlers
from app.api.routes import health_router
from app.api.routes.metrics import router as metrics_router
from app.api.routes.chat import router as chat_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.auth import router as auth_router
from app.api.routes.users import router as users_router
from app.api.routes.health import init_health_checker
from app.services.scheduled_tasks import ScheduledTaskService
from app.services.auth_service import AuthService
from app.services.user_service import UserService
from app.services.rbac_service import RBACService
from app.services.query_validator import QueryValidator

logger = structlog.get_logger(__name__)


async def _connect_redis() -> Redis | None:
    """Create one shared Redis client for the process, or None if Redis is down."""
    try:
        client = Redis.from_url(CacheConfig().get_redis_url())
        await client.ping()
        logger.info("redis_connected")
        return client
    except Exception as e:
        logger.warning("redis_not_available", error=str(e))
        return None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    logger.info("application_starting")
    settings = get_settings()

    init_health_checker()

    # Shared clients, created once and reused by every request
    app.state.redis = await _connect_redis()
    app.state.db_pool = None
    app.state.scheduled_task_service = None
    app.state.auth_service = None
    app.state.user_service = None
    app.state.rbac_service = None
    app.state.query_validator = None

    try:
        app.state.db_pool = await asyncpg.create_pool(
            settings.resolved_database_url,
            min_size=5,
            max_size=20,
            max_queries=50000,
            max_inactive_connection_lifetime=300,
            timeout=30,
        )
        logger.info("database_pool_created")
    except Exception as e:
        logger.error("database_pool_creation_failed", error=str(e), exc_info=True)

    if app.state.db_pool:
        try:
            service = ScheduledTaskService(db_pool=app.state.db_pool, redis_client=app.state.redis)
            await service.start()
            app.state.scheduled_task_service = service
            logger.info("scheduled_task_service_started")
        except Exception as e:
            logger.error("scheduled_task_service_init_failed", error=str(e), exc_info=True)

        auth_service = AuthService(db_pool=app.state.db_pool, redis_client=app.state.redis)
        rbac_service = RBACService(db_pool=app.state.db_pool)
        app.state.auth_service = auth_service
        app.state.user_service = UserService(db_pool=app.state.db_pool, auth_service=auth_service)
        app.state.rbac_service = rbac_service
        app.state.query_validator = QueryValidator(rbac_service=rbac_service)
        logger.info("auth_services_initialized")

    yield

    logger.info("application_shutting_down")
    if app.state.scheduled_task_service:
        await app.state.scheduled_task_service.stop()
    if app.state.db_pool:
        await app.state.db_pool.close()
    if app.state.redis:
        await app.state.redis.aclose()


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    settings = get_settings()
    configure_logging(log_level=os.getenv("LOG_LEVEL", "INFO"), json_output=True)

    app = FastAPI(
        title="Procurement Chatbot API",
        description="AI-powered chatbot for procurement data queries",
        version="1.0.0",
        lifespan=lifespan,
    )

    # Credentialed CORS must name its origins explicitly; "*" with cookies is unsafe.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-Correlation-ID"],
    )

    @app.middleware("http")
    async def add_correlation_id(request: Request, call_next):
        correlation_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
        set_correlation_id(correlation_id)
        request.state.correlation_id = correlation_id
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        return response

    setup_error_handlers(app)

    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(users_router)
    app.include_router(metrics_router)
    app.include_router(chat_router)
    app.include_router(dashboard_router, prefix="/api/dashboard", tags=["dashboard"])

    @app.get("/")
    async def root():
        return {"service": "Procurement Chatbot API", "version": "1.0.0", "status": "running"}

    logger.info("application_created")
    return app


app = create_app()
