"""
Authentication middleware for session validation.
"""
from typing import Optional
from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
import structlog
from uuid import UUID

from app.services.auth_service import AuthService

logger = structlog.get_logger(__name__)

SESSION_COOKIE_NAME = "session_token"


async def get_current_user(request: Request) -> Optional[dict]:
    """
    Get the current authenticated user from the request.
    This is a dependency function that can be used in route handlers.
    """
    # Check if user is already attached to request state (by middleware)
    if hasattr(request.state, "user") and request.state.user:
        return request.state.user
    
    # Try to get from session cookie
    session_token = request.cookies.get(SESSION_COOKIE_NAME)
    if not session_token:
        return None
    
    # Get auth service from app state
    auth_service = getattr(request.app.state, "auth_service", None)
    if not auth_service:
        logger.warning("auth_service_not_available")
        return None
    
    # Validate session
    user_id = await auth_service.validate_session(session_token)
    if not user_id:
        return None
    
    # Get user service
    user_service = getattr(request.app.state, "user_service", None)
    if not user_service:
        logger.warning("user_service_not_available")
        return None
    
    # Get user details
    user = await user_service.get_user_by_id(user_id)
    if not user or not user.get("is_active"):
        return None
    
    # Attach to request state for future use
    request.state.user = user
    request.state.user_id = user_id
    
    return user


async def require_auth(request: Request) -> dict:
    """
    Dependency that requires authentication.
    Raises HTTPException if user is not authenticated.
    """
    user = await get_current_user(request)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )
    return user


async def auth_middleware(request: Request, call_next):
    """
    Middleware to validate sessions and attach user to request state.
    This runs for all requests but doesn't block unauthenticated requests.
    """
    # Skip auth for public endpoints
    public_paths = ["/api/auth/login", "/api/health", "/"]
    if any(request.url.path.startswith(path) for path in public_paths):
        response = await call_next(request)
        return response
    
    # Try to get and validate session
    session_token = request.cookies.get(SESSION_COOKIE_NAME)
    if session_token:
        auth_service = getattr(request.app.state, "auth_service", None)
        if auth_service:
            user_id = await auth_service.validate_session(session_token)
            if user_id:
                user_service = getattr(request.app.state, "user_service", None)
                if user_service:
                    user = await user_service.get_user_by_id(user_id)
                    if user and user.get("is_active"):
                        request.state.user = user
                        request.state.user_id = user_id
    
    response = await call_next(request)
    return response

