"""
User management API routes (Admin only).
"""
from fastapi import APIRouter, Request, HTTPException, status, Depends, Query
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
import structlog
from uuid import UUID

from app.api.middleware.permissions import require_permission
from app.services.user_service import UserService
from app.services.rbac_service import RBACService

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/api/users", tags=["users"])


# Request/Response Models
class CreateUserRequest(BaseModel):
    username: str = Field(min_length=3, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role_id: UUID
    full_name: Optional[str] = None


class UpdateUserRequest(BaseModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    role_id: Optional[UUID] = None
    is_active: Optional[bool] = None
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)


class UserResponse(BaseModel):
    user_id: str
    username: str
    email: str
    full_name: Optional[str]
    role_id: Optional[str]
    role_name: Optional[str]
    is_active: bool
    last_login: Optional[str]
    created_at: str
    updated_at: Optional[str]


class UserListResponse(BaseModel):
    users: List[UserResponse]
    total: int


# Helper functions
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


@router.get("", response_model=UserListResponse)
async def list_users(
    http_request: Request,
    role_id: Optional[UUID] = Query(None),
    is_active: Optional[bool] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(require_permission("view_users"))
):
    """
    List users (admin/manager only).
    """
    user_service = get_user_service(http_request)
    
    users = await user_service.list_users(
        role_id=role_id,
        is_active=is_active,
        limit=limit,
        offset=offset
    )
    
    user_responses = [
        UserResponse(
            user_id=str(u["user_id"]),
            username=u["username"],
            email=u["email"],
            full_name=u.get("full_name"),
            role_id=str(u["role_id"]) if u.get("role_id") else None,
            role_name=u.get("role_name"),
            is_active=u.get("is_active", True),
            last_login=u["last_login"].isoformat() if u.get("last_login") else None,
            created_at=u["created_at"].isoformat() if u.get("created_at") else "",
            updated_at=u["updated_at"].isoformat() if u.get("updated_at") else None
        )
        for u in users
    ]
    
    return UserListResponse(users=user_responses, total=len(user_responses))


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    request: CreateUserRequest,
    http_request: Request,
    user: dict = Depends(require_permission("create_users"))
):
    """
    Create a new user (admin only).
    """
    user_service = get_user_service(http_request)
    
    try:
        new_user = await user_service.create_user(
            username=request.username,
            email=request.email,
            password=request.password,
            role_id=request.role_id,
            full_name=request.full_name
        )
        
        logger.info("user_created", user_id=str(new_user["user_id"]), created_by=str(user["user_id"]))
        
        return UserResponse(
            user_id=str(new_user["user_id"]),
            username=new_user["username"],
            email=new_user["email"],
            full_name=new_user.get("full_name"),
            role_id=str(new_user["role_id"]) if new_user.get("role_id") else None,
            role_name=new_user.get("role_name"),
            is_active=new_user.get("is_active", True),
            last_login=new_user["last_login"].isoformat() if new_user.get("last_login") else None,
            created_at=new_user["created_at"].isoformat() if new_user.get("created_at") else "",
            updated_at=new_user.get("updated_at").isoformat() if new_user.get("updated_at") else None
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    http_request: Request,
    user: dict = Depends(require_permission("view_users"))
):
    """
    Get user details (admin/manager only).
    """
    user_service = get_user_service(http_request)
    
    target_user = await user_service.get_user_by_id(user_id)
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return UserResponse(
        user_id=str(target_user["user_id"]),
        username=target_user["username"],
        email=target_user["email"],
        full_name=target_user.get("full_name"),
        role_id=str(target_user["role_id"]) if target_user.get("role_id") else None,
        role_name=target_user.get("role_name"),
        is_active=target_user.get("is_active", True),
        last_login=target_user["last_login"].isoformat() if target_user.get("last_login") else None,
        created_at=target_user["created_at"].isoformat() if target_user.get("created_at") else "",
        updated_at=target_user["updated_at"].isoformat() if target_user.get("updated_at") else None
    )


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    request: UpdateUserRequest,
    http_request: Request,
    user: dict = Depends(require_permission("update_users"))
):
    """
    Update user (admin only).
    """
    user_service = get_user_service(http_request)
    
    try:
        updated_user = await user_service.update_user(
            user_id=user_id,
            username=request.username,
            email=request.email,
            full_name=request.full_name,
            role_id=request.role_id,
            is_active=request.is_active,
            password=request.password
        )
        
        if not updated_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        # A password change or deactivation must end the user's existing sessions
        if request.password is not None or request.is_active is False:
            await user_service.auth_service.revoke_all_user_sessions(user_id)

        # UPDATE ... RETURNING has no role_name; re-read the joined row
        updated_user = await user_service.get_user_by_id(user_id) or updated_user

        logger.info("user_updated", user_id=str(user_id), updated_by=str(user["user_id"]))
        
        return UserResponse(
            user_id=str(updated_user["user_id"]),
            username=updated_user["username"],
            email=updated_user["email"],
            full_name=updated_user.get("full_name"),
            role_id=str(updated_user["role_id"]) if updated_user.get("role_id") else None,
            role_name=updated_user.get("role_name"),
            is_active=updated_user.get("is_active", True),
            last_login=updated_user["last_login"].isoformat() if updated_user.get("last_login") else None,
            created_at=updated_user["created_at"].isoformat() if updated_user.get("created_at") else "",
            updated_at=updated_user["updated_at"].isoformat() if updated_user.get("updated_at") else None
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: UUID,
    http_request: Request,
    user: dict = Depends(require_permission("delete_users"))
):
    """
    Deactivate user (admin only).
    """
    user_service = get_user_service(http_request)
    
    # Prevent self-deletion
    if str(user_id) == str(user["user_id"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate your own account"
        )
    
    success = await user_service.deactivate_user(user_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    logger.info("user_deactivated", user_id=str(user_id), deactivated_by=str(user["user_id"]))
    
    return None


@router.get("/roles/list")
async def list_roles(
    http_request: Request,
    user: dict = Depends(require_permission("view_users"))
):
    """
    List all available roles.
    """
    user_service = get_user_service(http_request)
    
    roles = await user_service.list_roles()
    
    return {"roles": roles}

