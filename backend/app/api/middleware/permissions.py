"""
Permission decorators and dependencies for route protection.
"""
from functools import wraps
from typing import List, Optional, Callable, Any
from fastapi import Request, HTTPException, status, Depends
import structlog

from app.api.middleware.auth_middleware import require_auth
from app.services.rbac_service import RBACService

logger = structlog.get_logger(__name__)


def require_permission(permission: str):
    """
    Dependency factory that requires a specific permission.
    
    Usage:
        @router.get("/protected")
        async def protected_route(user: dict = Depends(require_permission("view_dashboard"))):
            ...
    """
    async def permission_checker(
        request: Request,
        user: dict = Depends(require_auth)
    ) -> dict:
        """Check if user has the required permission."""
        user_id = user["user_id"]
        
        # Get RBAC service from app state
        rbac_service = getattr(request.app.state, "rbac_service", None)
        if not rbac_service:
            logger.error("rbac_service_not_available")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Permission system unavailable"
            )
        
        # Check if user is admin (admins have all permissions)
        is_admin = await rbac_service.is_admin(user_id)
        if is_admin:
            return user
        
        # Check specific permission
        has_permission = await rbac_service.check_permission(user_id, permission)
        if not has_permission:
            logger.warning(
                "permission_denied",
                user_id=str(user_id),
                permission=permission,
                username=user.get("username")
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: {permission}"
            )
        
        return user
    
    return permission_checker


def require_any_permission(permissions: List[str]):
    """
    Dependency factory that requires at least one of the specified permissions.
    
    Usage:
        @router.get("/protected")
        async def protected_route(user: dict = Depends(require_any_permission(["view_dashboard", "view_metrics"]))):
            ...
    """
    async def permission_checker(
        request: Request,
        user: dict = Depends(require_auth)
    ) -> dict:
        """Check if user has at least one of the required permissions."""
        user_id = user["user_id"]
        
        rbac_service = getattr(request.app.state, "rbac_service", None)
        if not rbac_service:
            logger.error("rbac_service_not_available")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Permission system unavailable"
            )
        
        # Check if user is admin
        is_admin = await rbac_service.is_admin(user_id)
        if is_admin:
            return user
        
        # Check if user has any of the permissions
        has_permission = await rbac_service.check_multiple_permissions(
            user_id,
            permissions,
            require_all=False
        )
        
        if not has_permission:
            logger.warning(
                "permission_denied",
                user_id=str(user_id),
                permissions=permissions,
                username=user.get("username")
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: requires one of {permissions}"
            )
        
        return user
    
    return permission_checker


def require_all_permissions(permissions: List[str]):
    """
    Dependency factory that requires all of the specified permissions.
    
    Usage:
        @router.get("/protected")
        async def protected_route(user: dict = Depends(require_all_permissions(["view_dashboard", "export_data"]))):
            ...
    """
    async def permission_checker(
        request: Request,
        user: dict = Depends(require_auth)
    ) -> dict:
        """Check if user has all of the required permissions."""
        user_id = user["user_id"]
        
        rbac_service = getattr(request.app.state, "rbac_service", None)
        if not rbac_service:
            logger.error("rbac_service_not_available")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Permission system unavailable"
            )
        
        # Check if user is admin
        is_admin = await rbac_service.is_admin(user_id)
        if is_admin:
            return user
        
        # Check if user has all permissions
        has_permission = await rbac_service.check_multiple_permissions(
            user_id,
            permissions,
            require_all=True
        )
        
        if not has_permission:
            logger.warning(
                "permission_denied",
                user_id=str(user_id),
                permissions=permissions,
                username=user.get("username")
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: requires all of {permissions}"
            )
        
        return user
    
    return permission_checker


def require_role(role_name: str):
    """
    Dependency factory that requires a specific role.
    
    Usage:
        @router.get("/admin-only")
        async def admin_route(user: dict = Depends(require_role("admin"))):
            ...
    """
    async def role_checker(
        request: Request,
        user: dict = Depends(require_auth)
    ) -> dict:
        """Check if user has the required role."""
        user_id = user["user_id"]
        
        rbac_service = getattr(request.app.state, "rbac_service", None)
        if not rbac_service:
            logger.error("rbac_service_not_available")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Permission system unavailable"
            )
        
        has_role = await rbac_service.has_role(user_id, role_name)
        if not has_role:
            logger.warning(
                "role_denied",
                user_id=str(user_id),
                role=role_name,
                username=user.get("username")
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role required: {role_name}"
            )
        
        return user
    
    return role_checker

