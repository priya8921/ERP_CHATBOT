"""
Authentication API routes.
"""
from fastapi import APIRouter, Request, Response, HTTPException, status, Depends
from pydantic import BaseModel
from typing import Optional
import structlog

from app.api.middleware.auth_middleware import require_auth
from app.core.config import get_settings
from app.services.auth_service import AuthService, SESSION_COOKIE_NAME, SESSION_EXPIRY_HOURS
from app.services.user_service import UserService
from app.services.rbac_service import RBACService

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/api/auth", tags=["auth"])

# Hash of a random throwaway password, used to equalise login timing
_DUMMY_HASH = AuthService.hash_password("not-a-real-password-placeholder")



# Request/Response Models
class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    user: dict
    message: str


class UserResponse(BaseModel):
    user_id: str
    username: str
    email: str
    full_name: Optional[str]
    role_name: Optional[str]
    is_active: bool


class PermissionsResponse(BaseModel):
    permissions: list[str]


# Helper function to get services from app state
def get_auth_service(request: Request) -> AuthService:
    """Get auth service from app state."""
    auth_service = getattr(request.app.state, "auth_service", None)
    if not auth_service:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service not available"
        )
    return auth_service


def get_user_service(request: Request) -> UserService:
    """Get user service from app state."""
    user_service = getattr(request.app.state, "user_service", None)
    if not user_service:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="User service not available"
        )
    return user_service


def get_rbac_service(request: Request) -> RBACService:
    """Get RBAC service from app state."""
    rbac_service = getattr(request.app.state, "rbac_service", None)
    if not rbac_service:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="RBAC service not available"
        )
    return rbac_service


@router.post("/login", response_model=LoginResponse)
async def login(
    request: LoginRequest,
    http_request: Request,
    response: Response
):
    """
    Login endpoint.
    Validates credentials and creates a session.
    """
    auth_service = get_auth_service(http_request)
    user_service = get_user_service(http_request)
    
    invalid = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid username or password"
    )

    user = await user_service.get_user_by_username(request.username)
    if not user:
        # Burn a bcrypt verify anyway so response time doesn't reveal unknown usernames
        auth_service.verify_password(request.password, _DUMMY_HASH)
        logger.warning("login_failed_user_not_found", username=request.username)
        raise invalid

    # Password first: account state is only revealed to someone who knows the password
    password_hash = user.get("password_hash")
    if not password_hash or not auth_service.verify_password(request.password, password_hash):
        logger.warning("login_failed_invalid_password", username=request.username)
        raise invalid

    if not user.get("is_active"):
        logger.warning("login_failed_inactive_user", username=request.username)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )
    
    # Create session
    user_id = user["user_id"]
    session_token = await auth_service.create_session(user_id)
    
    # Update last login
    await auth_service.update_last_login(user_id)
    
    # Prepare user response (without password)
    user_response = {
        "user_id": str(user["user_id"]),
        "username": user["username"],
        "email": user["email"],
        "full_name": user.get("full_name"),
        "role_name": user.get("role_name"),
        "is_active": user.get("is_active", True)
    }
    
    # Set HTTP-only cookie
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_token,
        max_age=SESSION_EXPIRY_HOURS * 3600,
        httponly=True,
        secure=get_settings().cookie_secure,
        samesite="lax"
    )
    
    logger.info("login_successful", username=request.username, user_id=str(user_id))
    
    return LoginResponse(
        user=user_response,
        message="Login successful"
    )


@router.post("/logout")
async def logout(
    http_request: Request,
    response: Response,
    user: dict = Depends(require_auth)
):
    """
    Logout endpoint.
    Revokes the current session.
    """
    auth_service = get_auth_service(http_request)
    
    # Get session token from cookie
    session_token = http_request.cookies.get(SESSION_COOKIE_NAME)
    if session_token:
        await auth_service.revoke_session(session_token)
    
    # Clear cookie
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        secure=get_settings().cookie_secure,
        samesite="lax"
    )
    
    logger.info("logout_successful", user_id=str(user["user_id"]))
    
    return {"message": "Logout successful"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    http_request: Request,
    user: dict = Depends(require_auth)
):
    """
    Get current user information.
    """
    return UserResponse(
        user_id=str(user["user_id"]),
        username=user["username"],
        email=user["email"],
        full_name=user.get("full_name"),
        role_name=user.get("role_name"),
        is_active=user.get("is_active", True)
    )


@router.get("/permissions", response_model=PermissionsResponse)
async def get_user_permissions(
    http_request: Request,
    user: dict = Depends(require_auth)
):
    """
    Get current user's permissions.
    """
    rbac_service = get_rbac_service(http_request)
    user_id = user["user_id"]
    
    permissions = await rbac_service.get_user_permissions(user_id)
    
    return PermissionsResponse(permissions=permissions)

