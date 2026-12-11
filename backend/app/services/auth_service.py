"""
Authentication service for user authentication and session management.
"""
import secrets
import structlog
from datetime import datetime, timedelta, timezone
from typing import Optional, List
from uuid import UUID
import asyncpg
from passlib.context import CryptContext
from redis.asyncio import Redis

from app.core.config import get_settings

logger = structlog.get_logger(__name__)

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)

# Session configuration
SESSION_COOKIE_NAME = "session_token"
SESSION_EXPIRY_HOURS = get_settings().session_expiry_hours


class AuthService:
    """Service for authentication and session management."""
    
    def __init__(self, db_pool: asyncpg.Pool, redis_client: Optional[Redis] = None):
        self.db_pool = db_pool
        self.redis_client = redis_client
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password using bcrypt."""
        return pwd_context.hash(password)
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash."""
        return pwd_context.verify(plain_password, hashed_password)
    
    async def create_session(self, user_id: UUID) -> str:
        """Create a new session for a user and return the session token."""
        # Generate a secure session token
        session_token = secrets.token_urlsafe(32)
        
        # Calculate expiration time
        expires_at = datetime.now(timezone.utc) + timedelta(hours=SESSION_EXPIRY_HOURS)
        
        # Store session in Redis if available
        if self.redis_client:
            try:
                session_key = f"session:{session_token}"
                session_data = {
                    "user_id": str(user_id),
                    "expires_at": expires_at.isoformat()
                }
                # Store in Redis with TTL
                await self.redis_client.setex(
                    session_key,
                    int(SESSION_EXPIRY_HOURS * 3600),  # TTL in seconds
                    str(user_id)  # Simple storage, just user_id
                )
                logger.info("session_created_redis", user_id=str(user_id), expires_at=expires_at.isoformat())
            except Exception as e:
                logger.warning("redis_session_storage_failed", error=str(e))
        
        # Also store in database for tracking
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO sessions (session_id, user_id, expires_at)
                    VALUES ($1, $2, $3)
                    ON CONFLICT (session_id) DO UPDATE
                    SET user_id = $2, expires_at = $3, created_at = CURRENT_TIMESTAMP
                    """,
                    session_token,
                    user_id,
                    expires_at
                )
        except Exception as e:
            logger.error("database_session_storage_failed", error=str(e))
        
        return session_token
    
    async def validate_session(self, session_token: str) -> Optional[UUID]:
        """Validate a session token and return the user_id if valid."""
        if not session_token:
            return None
        
        # First check Redis cache
        if self.redis_client:
            try:
                session_key = f"session:{session_token}"
                user_id_str = await self.redis_client.get(session_key)
                if user_id_str:
                    user_id = UUID(user_id_str.decode() if isinstance(user_id_str, bytes) else user_id_str)
                    logger.debug("session_validated_redis", user_id=str(user_id))
                    return user_id
            except Exception as e:
                logger.warning("redis_session_validation_failed", error=str(e))
        
        # Fallback to database
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT user_id, expires_at
                    FROM sessions
                    WHERE session_id = $1 AND expires_at > CURRENT_TIMESTAMP
                    """,
                    session_token
                )
                
                if row:
                    user_id = row['user_id']
                    # Update Redis cache if available
                    if self.redis_client:
                        try:
                            session_key = f"session:{session_token}"
                            expires_at = row['expires_at']
                            if expires_at.tzinfo is None:
                                expires_at = expires_at.replace(tzinfo=timezone.utc)
                            ttl = int((expires_at - datetime.now(timezone.utc)).total_seconds())
                            if ttl > 0:
                                await self.redis_client.setex(
                                    session_key,
                                    ttl,
                                    str(user_id)
                                )
                        except Exception:
                            pass
                    
                    logger.debug("session_validated_database", user_id=str(user_id))
                    return user_id
        except Exception as e:
            logger.error("database_session_validation_failed", error=str(e))
        
        return None
    
    async def revoke_session(self, session_token: str) -> None:
        """Revoke a session token."""
        # Remove from Redis
        if self.redis_client:
            try:
                session_key = f"session:{session_token}"
                await self.redis_client.delete(session_key)
            except Exception as e:
                logger.warning("redis_session_revocation_failed", error=str(e))
        
        # Remove from database
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    "DELETE FROM sessions WHERE session_id = $1",
                    session_token
                )
        except Exception as e:
            logger.error("database_session_revocation_failed", error=str(e))
    
    async def revoke_all_user_sessions(self, user_id: UUID) -> None:
        """Revoke all sessions for a user (database rows and their Redis cache keys)."""
        tokens: List[str] = []
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(
                    "DELETE FROM sessions WHERE user_id = $1 RETURNING session_id",
                    user_id
                )
                tokens = [row["session_id"] for row in rows]
        except Exception as e:
            logger.error("database_user_sessions_revocation_failed", error=str(e))

        # Redis is checked before the database in validate_session, so its keys must go too
        if self.redis_client and tokens:
            try:
                await self.redis_client.delete(*(f"session:{t}" for t in tokens))
            except Exception as e:
                logger.warning("redis_user_sessions_revocation_failed", error=str(e))
    
    async def get_user_permissions(self, user_id: UUID) -> List[str]:
        """Get all permissions for a user based on their role."""
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT DISTINCT p.permission_name
                    FROM users u
                    JOIN roles r ON u.role_id = r.role_id
                    JOIN role_permissions rp ON r.role_id = rp.role_id
                    JOIN permissions p ON rp.permission_id = p.permission_id
                    WHERE u.user_id = $1 AND u.is_active = TRUE
                    """,
                    user_id
                )
                return [row['permission_name'] for row in rows]
        except Exception as e:
            logger.error("get_user_permissions_failed", user_id=str(user_id), error=str(e))
            return []
    
    async def update_last_login(self, user_id: UUID) -> None:
        """Update the last login timestamp for a user."""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    "UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE user_id = $1",
                    user_id
                )
        except Exception as e:
            logger.warning("update_last_login_failed", user_id=str(user_id), error=str(e))

