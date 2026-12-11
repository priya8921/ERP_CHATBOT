---
name: RBAC and Login Implementation
overview: Implement Role-Based Access Control (RBAC) with session-based authentication, including database schema for users/roles/permissions, login page, protected routes, and permission middleware.
todos:
  - id: db_schema
    content: Create database migration script with users, roles, permissions, and role_permissions tables
    status: completed
  - id: auth_service
    content: Implement authentication service with password hashing and session management
    status: completed
  - id: user_service
    content: Implement user service for CRUD operations
    status: completed
  - id: rbac_service
    content: Implement RBAC service for permission checking
    status: completed
  - id: auth_middleware
    content: Create session middleware to validate requests and attach user to request state
    status: completed
  - id: permission_decorator
    content: Create permission decorators for route protection
    status: completed
  - id: auth_routes
    content: Implement authentication API routes (login, logout, me, permissions)
    status: completed
  - id: user_routes
    content: Implement user management API routes (admin only)
    status: completed
  - id: protect_existing_routes
    content: Add permission checks to existing chat, dashboard, and metrics routes
    status: completed
  - id: auth_context
    content: Create React AuthContext and useAuth hook
    status: completed
  - id: login_page
    content: Create login page component with form and error handling
    status: completed
  - id: protected_route
    content: Create ProtectedRoute component for route guarding
    status: completed
  - id: auth_api_service
    content: Create frontend auth API service for login/logout
    status: completed
  - id: update_app_routing
    content: Update App.jsx to integrate authentication and protected routes
    status: completed
  - id: update_components_permissions
    content: Update existing components to check and respect permissions
    status: completed
---

# RBAC and Login Implementation Plan

## Overview

Implement a comprehensive RBAC system with session-based authentication. This includes database schema, authentication endpoints, login UI, protected routes, and permission-based access control.

## Architecture

```mermaid
flowchart TD
    User[User] -->|Login| LoginPage[Login Page]
    LoginPage -->|POST /api/auth/login| AuthAPI[Auth API]
    AuthAPI -->|Validate| DB[(PostgreSQL)]
    AuthAPI -->|Create Session| Redis[(Redis Cache)]
    AuthAPI -->|Set Cookie| User
    User -->|Request| ProtectedRoute[Protected Route]
    ProtectedRoute -->|Check Session| SessionMiddleware[Session Middleware]
    SessionMiddleware -->|Validate| Redis
    SessionMiddleware -->|Check Permissions| RBACMiddleware[RBAC Middleware]
    RBACMiddleware -->|Allow/Deny| ProtectedRoute
```

## Database Schema

### New Tables

**1. `users` table**

- `user_id` (UUID, PK)
- `username` (VARCHAR, UNIQUE)
- `email` (VARCHAR, UNIQUE)
- `password_hash` (VARCHAR) - bcrypt hashed
- `full_name` (VARCHAR)
- `role_id` (UUID, FK to roles)
- `is_active` (BOOLEAN, default true)
- `last_login` (TIMESTAMP)
- `created_at`, `updated_at` (TIMESTAMP)

**2. `roles` table**

- `role_id` (UUID, PK)
- `role_name` (VARCHAR, UNIQUE) - 'admin', 'manager', 'analyst'
- `description` (TEXT)
- `created_at` (TIMESTAMP)

**3. `permissions` table**

- `permission_id` (UUID, PK)
- `permission_name` (VARCHAR, UNIQUE) - e.g., 'view_dashboard', 'query_data', 'manage_users'
- `resource` (VARCHAR) - e.g., 'dashboard', 'chat', 'users'
- `action` (VARCHAR) - e.g., 'read', 'write', 'delete'
- `description` (TEXT)

**4. `role_permissions` table (Many-to-Many)**

- `role_id` (UUID, FK)
- `permission_id` (UUID, FK)
- PRIMARY KEY (role_id, permission_id)

**5. `sessions` table (optional, for session tracking)**

- `session_id` (VARCHAR, PK)
- `user_id` (UUID, FK)
- `expires_at` (TIMESTAMP)
- `created_at` (TIMESTAMP)

### Migration Script

Create `backend/database/migrations/001_add_auth_tables.sql` with all table definitions and initial data:

- Default roles (admin, manager, analyst)
- Default permissions
- Role-permission mappings
- Default admin user (password from env var)

## Backend Implementation

### 1. Authentication Service

**File:** `backend/app/services/auth_service.py`

- `hash_password(password: str) -> str` - bcrypt hashing
- `verify_password(password: str, hash: str) -> bool`
- `create_session(user_id: UUID) -> str` - generate session token
- `validate_session(session_token: str) -> Optional[UUID]` - validate and return user_id
- `revoke_session(session_token: str) -> None`
- `get_user_permissions(user_id: UUID) -> List[str]` - fetch user's permissions

### 2. User Service

**File:** `backend/app/services/user_service.py`

- `create_user(username, email, password, role_id, full_name) -> User`
- `get_user_by_id(user_id: UUID) -> Optional[User]`
- `get_user_by_username(username: str) -> Optional[User]`
- `update_user(user_id, **kwargs) -> User`
- `list_users(role_id: Optional[UUID] = None) -> List[User]`
- `deactivate_user(user_id: UUID) -> None`

### 3. RBAC Service

**File:** `backend/app/services/rbac_service.py`

- `check_permission(user_id: UUID, permission: str) -> bool`
- `has_role(user_id: UUID, role_name: str) -> bool`
- `get_user_role(user_id: UUID) -> Optional[Role]`
- `get_role_permissions(role_id: UUID) -> List[Permission]`

### 4. Session Middleware

**File:** `backend/app/api/middleware/auth_middleware.py`

- Extract session token from cookie
- Validate session in Redis
- Attach user info to `request.state.user`
- Handle unauthenticated requests

### 5. Permission Decorator

**File:** `backend/app/api/middleware/permissions.py`

- `require_permission(permission: str)` decorator
- `require_role(role_name: str)` decorator
- Check permissions before route execution

### 6. Auth Routes

**File:** `backend/app/api/routes/auth.py`

- `POST /api/auth/login` - Login endpoint
  - Validate credentials
  - Create session
  - Set HTTP-only cookie
  - Return user info (without password)
- `POST /api/auth/logout` - Logout endpoint
  - Revoke session
  - Clear cookie
- `GET /api/auth/me` - Get current user info
- `GET /api/auth/permissions` - Get current user's permissions

### 7. User Management Routes (Admin only)

**File:** `backend/app/api/routes/users.py`

- `GET /api/users` - List users (admin/manager)
- `POST /api/users` - Create user (admin only)
- `GET /api/users/{user_id}` - Get user details
- `PUT /api/users/{user_id}` - Update user (admin only)
- `DELETE /api/users/{user_id}` - Deactivate user (admin only)

### 8. Update Existing Routes

Protect existing routes with permission checks:

- `backend/app/api/routes/chat.py` - Require 'query_data' permission
- `backend/app/api/routes/dashboard.py` - Require 'view_dashboard' permission
- `backend/app/api/routes/metrics.py` - Require 'view_metrics' permission

### 9. Dependencies

Add to `backend/requirements.txt`:

- `python-jose[cryptography]>=3.3.0` - JWT alternative or session tokens
- `passlib[bcrypt]>=1.7.4` - Password hashing
- `itsdangerous>=2.1.0` - Session token signing

## Frontend Implementation

### 1. Auth Context

**File:** `frontend/src/context/AuthContext.jsx`

- `AuthProvider` component
- `useAuth()` hook
- State: `user`, `isAuthenticated`, `isLoading`
- Methods: `login(username, password)`, `logout()`, `checkAuth()`

### 2. Protected Route Component

**File:** `frontend/src/components/ProtectedRoute.jsx`

- Wrapper component for protected routes
- Redirects to login if not authenticated
- Checks permissions if provided

### 3. Login Page

**File:** `frontend/src/components/Login.jsx`

- Login form (username/email, password)
- Error handling
- Loading states
- Redirect after successful login
- Styled with pastel green theme (#93C572)

### 4. Update App.jsx

**File:** `frontend/src/App.jsx`

- Wrap app with `AuthProvider`
- Add routing logic (login vs main app)
- Protect main routes with `ProtectedRoute`

### 5. API Service

**File:** `frontend/src/services/authApi.js`

- `login(username, password)`
- `logout()`
- `getCurrentUser()`
- `getPermissions()`
- Handle cookies automatically (credentials: 'include')

### 6. Update Existing Components

- `ChatContainer.jsx` - Check 'query_data' permission
- `DashboardCards.jsx` - Check 'view_dashboard' permission
- Show/hide features based on permissions

## Configuration

### Environment Variables

Add to `backend/.env`:

- `SECRET_KEY` - For session token signing
- `SESSION_EXPIRY_HOURS=24` - Session expiration
- `DEFAULT_ADMIN_PASSWORD` - Initial admin password
- `BCRYPT_ROUNDS=12` - Password hashing rounds

### CORS Update

Update `backend/app/main.py` CORS settings:

- `allow_credentials=True` (already set)
- Ensure frontend origin is in `allow_origins`

## Security Best Practices

1. **Password Security**

   - Use bcrypt with 12+ rounds
   - Enforce password complexity (min length, special chars)
   - Never store plain passwords

2. **Session Security**

   - HTTP-only cookies (prevents XSS)
   - Secure flag in production (HTTPS)
   - SameSite attribute
   - Short expiration times
   - Store sessions in Redis with TTL

3. **Permission Checks**

   - Always verify on backend (never trust frontend)
   - Use middleware for consistent checks
   - Log permission denials

4. **Rate Limiting**

   - Limit login attempts (prevent brute force)
   - Use Redis for attempt tracking

5. **Input Validation**

   - Validate all user inputs
   - Sanitize username/email
   - Use Pydantic models for validation

## Default Permissions Structure

**Admin Role:**

- All permissions (wildcard or explicit list)

**Manager Role:**

- `view_dashboard`
- `query_data`
- `view_metrics`
- `view_reports`
- `export_data`

**Analyst Role:**

- `query_data`
- `view_metrics`
- `view_reports`
- `export_data`

## Testing Considerations

1. Unit tests for auth service
2. Integration tests for login/logout flow
3. Permission check tests
4. Session expiration tests
5. Frontend auth flow tests

## Migration Path

1. Create database tables
2. Add auth services (backend)
3. Add login page (frontend)
4. Protect