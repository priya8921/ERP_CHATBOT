"""
Main FastAPI application with all integrations.
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import uuid
from contextlib import asynccontextmanager
import structlog

from app.core.logging_config import configure_logging, set_correlation_id
from app.core.config import CacheConfig
from app.api.middleware.error_handler import setup_error_handlers
from app.api.routes import health_router
from app.api.routes.streaming import router as streaming_router
from app.api.routes.metrics import router as metrics_router
from app.api.routes.chat import router as chat_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.auth import router as auth_router
from app.api.routes.users import router as users_router
from app.api.routes.health import init_health_checker
from app.api.middleware.auth_middleware import auth_middleware
from app.services.scheduled_tasks import ScheduledTaskService
from app.services.auth_service import AuthService
from app.services.user_service import UserService
from app.services.rbac_service import RBACService
from app.services.query_validator import QueryValidator
from app.core.config import CacheConfig
import os
import asyncio

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("application_starting")
    
    # Initialize health checker (with actual clients when available)
    init_health_checker()
    
    # Initialize database connection pool and store in app state
    database_url = os.getenv("DATABASE_URL", "postgresql://procurement_user:procurement_pass@postgres:5432/procurement_db")
    try:
        import asyncpg
        # Optimized connection pool for better concurrency
        db_pool = await asyncpg.create_pool(
            database_url,
            min_size=5,  # Increased from 2
            max_size=20,  # Increased from 10 for better concurrency
            max_queries=50000,  # Maximum queries per connection
            max_inactive_connection_lifetime=300,  # 5 minutes
            timeout=30  # Connection timeout
        )
        app.state.db_pool = db_pool
        logger.info("database_pool_created_and_stored_in_app_state")
    except Exception as e:
        logger.error("database_pool_creation_failed", error=str(e), exc_info=True)
        app.state.db_pool = None
    
    # Initialize scheduled task service for dashboard metrics
    scheduled_task_service = None
    if app.state.db_pool:
        try:
            cache_config = CacheConfig()
            from redis.asyncio import Redis
            redis_client = None
            try:
                redis_client = Redis.from_url(cache_config.get_redis_url())
                await redis_client.ping()
                logger.info("redis_connected_for_scheduled_tasks")
            except Exception as e:
                logger.warning("redis_not_available_for_scheduled_tasks", error=str(e))
                redis_client = None
            
            scheduled_task_service = ScheduledTaskService(
                db_pool=app.state.db_pool,
                redis_client=redis_client
            )
            await scheduled_task_service.start()
            app.state.scheduled_task_service = scheduled_task_service
            logger.info("scheduled_task_service_started")
        except Exception as e:
            logger.error("scheduled_task_service_init_failed", error=str(e), exc_info=True)
            app.state.scheduled_task_service = None
        
        # Initialize auth services
        try:
            auth_service = AuthService(db_pool=app.state.db_pool, redis_client=redis_client)
            app.state.auth_service = auth_service
            
            user_service = UserService(db_pool=app.state.db_pool, auth_service=auth_service)
            app.state.user_service = user_service
            
            rbac_service = RBACService(db_pool=app.state.db_pool)
            app.state.rbac_service = rbac_service
            
            query_validator = QueryValidator(rbac_service=rbac_service)
            app.state.query_validator = query_validator
            
            logger.info("auth_services_initialized")
        except Exception as e:
            logger.error("auth_services_init_failed", error=str(e), exc_info=True)
            app.state.auth_service = None
            app.state.user_service = None
            app.state.rbac_service = None
            app.state.query_validator = None
    
    yield
    
    # Shutdown
    logger.info("application_shutting_down")
    
    # Stop scheduled task service
    if hasattr(app.state, 'scheduled_task_service') and app.state.scheduled_task_service:
        await app.state.scheduled_task_service.stop()
        logger.info("scheduled_task_service_stopped")
    
    # Close database pool
    if hasattr(app.state, 'db_pool') and app.state.db_pool:
        await app.state.db_pool.close()
        logger.info("database_pool_closed")


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    # Configure logging
    configure_logging(log_level="INFO", json_output=True)
    
    app = FastAPI(
        title="Procurement Chatbot API",
        description="AI-powered chatbot for procurement data queries",
        version="1.0.0",
        lifespan=lifespan
    )
    
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Correlation ID middleware
    @app.middleware("http")
    async def add_correlation_id(request: Request, call_next):
        correlation_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
        set_correlation_id(correlation_id)
        request.state.correlation_id = correlation_id
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        return response
    
    # Auth middleware (runs after correlation ID)
    @app.middleware("http")
    async def auth_middleware_wrapper(request: Request, call_next):
        return await auth_middleware(request, call_next)
    
    # Setup error handlers
    setup_error_handlers(app)
    
    # Include routers
    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(users_router)
    app.include_router(streaming_router)
    app.include_router(metrics_router)
    app.include_router(chat_router)
    app.include_router(dashboard_router, prefix="/api/dashboard", tags=["dashboard"])
    
    logger.info("application_created")
    
    return app


app = create_app()


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Procurement Chatbot API",
        "version": "1.0.0",
        "status": "running"
    }

