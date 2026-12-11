"""
User service for user management operations.
"""
import structlog
from typing import Optional, List, Dict, Any
from uuid import UUID
import asyncpg
from datetime import datetime

from app.services.auth_service import AuthService

logger = structlog.get_logger(__name__)


class UserService:
    """Service for user management operations."""
    
    def __init__(self, db_pool: asyncpg.Pool, auth_service: AuthService):
        self.db_pool = db_pool
        self.auth_service = auth_service
    
    async def create_user(
        self,
        username: str,
        email: str,
        password: str,
        role_id: UUID,
        full_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a new user."""
        try:
            # Hash the password
            password_hash = self.auth_service.hash_password(password)
            
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    INSERT INTO users (username, email, password_hash, full_name, role_id)
                    VALUES ($1, $2, $3, $4, $5)
                    RETURNING user_id, username, email, full_name, role_id, is_active, created_at
                    """,
                    username,
                    email,
                    password_hash,
                    full_name,
                    role_id
                )
                
                user = dict(row)
                logger.info("user_created", user_id=str(user['user_id']), username=username)
                return user
        except asyncpg.UniqueViolationError as e:
            logger.error("user_creation_failed_unique", username=username, email=email, error=str(e))
            raise ValueError(f"User with username '{username}' or email '{email}' already exists")
        except Exception as e:
            logger.error("user_creation_failed", username=username, error=str(e))
            raise
    
    async def get_user_by_id(self, user_id: UUID) -> Optional[Dict[str, Any]]:
        """Get a user by ID."""
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT u.user_id, u.username, u.email, u.full_name, u.role_id, 
                           u.is_active, u.last_login, u.created_at, u.updated_at,
                           r.role_name
                    FROM users u
                    LEFT JOIN roles r ON u.role_id = r.role_id
                    WHERE u.user_id = $1
                    """,
                    user_id
                )
                
                if row:
                    return dict(row)
                return None
        except Exception as e:
            logger.error("get_user_by_id_failed", user_id=str(user_id), error=str(e))
            return None
    
    async def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Get a user by username."""
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT u.user_id, u.username, u.email, u.password_hash, u.full_name, 
                           u.role_id, u.is_active, u.last_login, u.created_at, u.updated_at,
                           r.role_name
                    FROM users u
                    LEFT JOIN roles r ON u.role_id = r.role_id
                    WHERE u.username = $1
                    """,
                    username
                )
                
                if row:
                    return dict(row)
                return None
        except Exception as e:
            logger.error("get_user_by_username_failed", username=username, error=str(e))
            return None
    
    async def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Get a user by email."""
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT u.user_id, u.username, u.email, u.password_hash, u.full_name, 
                           u.role_id, u.is_active, u.last_login, u.created_at, u.updated_at,
                           r.role_name
                    FROM users u
                    LEFT JOIN roles r ON u.role_id = r.role_id
                    WHERE u.email = $1
                    """,
                    email
                )
                
                if row:
                    return dict(row)
                return None
        except Exception as e:
            logger.error("get_user_by_email_failed", email=email, error=str(e))
            return None
    
    async def update_user(
        self,
        user_id: UUID,
        username: Optional[str] = None,
        email: Optional[str] = None,
        full_name: Optional[str] = None,
        role_id: Optional[UUID] = None,
        is_active: Optional[bool] = None,
        password: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Update a user."""
        try:
            updates = []
            params = []
            param_count = 1
            
            if username is not None:
                updates.append(f"username = ${param_count}")
                params.append(username)
                param_count += 1
            
            if email is not None:
                updates.append(f"email = ${param_count}")
                params.append(email)
                param_count += 1
            
            if full_name is not None:
                updates.append(f"full_name = ${param_count}")
                params.append(full_name)
                param_count += 1
            
            if role_id is not None:
                updates.append(f"role_id = ${param_count}")
                params.append(role_id)
                param_count += 1
            
            if is_active is not None:
                updates.append(f"is_active = ${param_count}")
                params.append(is_active)
                param_count += 1
            
            if password is not None:
                password_hash = self.auth_service.hash_password(password)
                updates.append(f"password_hash = ${param_count}")
                params.append(password_hash)
                param_count += 1
            
            if not updates:
                # No updates provided
                return await self.get_user_by_id(user_id)
            
            params.append(user_id)
            
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(
                    f"""
                    UPDATE users
                    SET {', '.join(updates)}, updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = ${param_count}
                    RETURNING user_id, username, email, full_name, role_id, is_active, last_login, created_at, updated_at
                    """,
                    *params
                )
                
                if row:
                    logger.info("user_updated", user_id=str(user_id))
                    return dict(row)
                return None
        except asyncpg.UniqueViolationError as e:
            logger.error("user_update_failed_unique", user_id=str(user_id), error=str(e))
            raise ValueError("Username or email already exists")
        except Exception as e:
            logger.error("user_update_failed", user_id=str(user_id), error=str(e))
            raise
    
    async def list_users(
        self,
        role_id: Optional[UUID] = None,
        is_active: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List users with optional filters."""
        try:
            conditions = []
            params = []
            param_count = 1
            
            if role_id is not None:
                conditions.append(f"u.role_id = ${param_count}")
                params.append(role_id)
                param_count += 1
            
            if is_active is not None:
                conditions.append(f"u.is_active = ${param_count}")
                params.append(is_active)
                param_count += 1
            
            where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""
            
            params.extend([limit, offset])
            
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(
                    f"""
                    SELECT u.user_id, u.username, u.email, u.full_name, u.role_id, 
                           u.is_active, u.last_login, u.created_at, u.updated_at,
                           r.role_name
                    FROM users u
                    LEFT JOIN roles r ON u.role_id = r.role_id
                    {where_clause}
                    ORDER BY u.created_at DESC
                    LIMIT ${param_count} OFFSET ${param_count + 1}
                    """,
                    *params
                )
                
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error("list_users_failed", error=str(e))
            return []
    
    async def deactivate_user(self, user_id: UUID) -> bool:
        """Deactivate a user (soft delete)."""
        try:
            async with self.db_pool.acquire() as conn:
                result = await conn.execute(
                    "UPDATE users SET is_active = FALSE, updated_at = CURRENT_TIMESTAMP WHERE user_id = $1",
                    user_id
                )
                
                if result == "UPDATE 1":
                    # Revoke all sessions for this user
                    await self.auth_service.revoke_all_user_sessions(user_id)
                    logger.info("user_deactivated", user_id=str(user_id))
                    return True
                return False
        except Exception as e:
            logger.error("user_deactivation_failed", user_id=str(user_id), error=str(e))
            return False
    
    async def get_role_by_name(self, role_name: str) -> Optional[Dict[str, Any]]:
        """Get a role by name."""
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(
                    "SELECT role_id, role_name, description, created_at FROM roles WHERE role_name = $1",
                    role_name
                )
                
                if row:
                    return dict(row)
                return None
        except Exception as e:
            logger.error("get_role_by_name_failed", role_name=role_name, error=str(e))
            return None
    
    async def list_roles(self) -> List[Dict[str, Any]]:
        """List all roles."""
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(
                    "SELECT role_id, role_name, description, created_at FROM roles ORDER BY role_name"
                )
                
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error("list_roles_failed", error=str(e))
            return []

