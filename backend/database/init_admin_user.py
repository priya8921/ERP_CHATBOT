#!/usr/bin/env python3
"""
Initialize default admin user.
Run this script after running the migration to create the first admin user.
"""
import asyncio
import os
import secrets
import sys
from pathlib import Path

import asyncpg

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.services.auth_service import AuthService
from app.services.user_service import UserService

async def init_admin_user():
    """Create default admin user."""
    # Get database URL
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql://procurement_user:procurement_pass@localhost:5434/procurement_db"
    )
    
    # Use DEFAULT_ADMIN_PASSWORD if set; otherwise generate a strong one-time password
    admin_password = os.getenv("DEFAULT_ADMIN_PASSWORD") or secrets.token_urlsafe(16)
    admin_username = os.getenv("DEFAULT_ADMIN_USERNAME", "admin")
    admin_email = os.getenv("DEFAULT_ADMIN_EMAIL", "admin@analytra.com")
    admin_full_name = os.getenv("DEFAULT_ADMIN_FULL_NAME", "Administrator")
    
    try:
        # Create database pool
        db_pool = await asyncpg.create_pool(database_url, min_size=1, max_size=5)
        
        # Initialize services
        auth_service = AuthService(db_pool=db_pool, redis_client=None)
        user_service = UserService(db_pool=db_pool, auth_service=auth_service)
        
        # Check if admin user already exists
        existing_user = await user_service.get_user_by_username(admin_username)
        if existing_user:
            print(f"Admin user '{admin_username}' already exists.")
            await db_pool.close()
            return
        
        # Get admin role
        admin_role = await user_service.get_role_by_name("admin")
        if not admin_role:
            print("ERROR: Admin role not found. Please run the migration first.")
            await db_pool.close()
            sys.exit(1)
        
        # Create admin user
        admin_user = await user_service.create_user(
            username=admin_username,
            email=admin_email,
            password=admin_password,
            role_id=admin_role["role_id"],
            full_name=admin_full_name
        )
        
        print(f"✅ Admin user created successfully!")
        print(f"   Username: {admin_username}")
        print(f"   Email: {admin_email}")
        print(f"   Password: {admin_password}")
        print(f"   ⚠️  Please change the default password after first login!")
        
        await db_pool.close()
        
    except Exception as e:
        print(f"ERROR: Failed to create admin user: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(init_admin_user())

