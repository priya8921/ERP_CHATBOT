# Frontend API Connection Fix

## Problem
The dashboard was showing "Service Unavailable" error because the frontend couldn't connect to the backend API.

## Solution
Created a centralized API configuration that works in both development and production modes.

## Changes Made

### 1. Created API Configuration (`frontend/src/config/api.js`)
- Centralized API URL management
- Supports environment variables for production
- Falls back to `http://localhost:8000` if not configured
- Works with Vite proxy in development

### 2. Updated Components
All components now use `getApiUrl()` function:
- `DashboardCards.jsx` - Dashboard metrics
- `SpendDetailsModal.jsx` - Spend details
- `SalesDetailsModal.jsx` - Sales details
- `SavingsDetailsModal.jsx` - Savings details
- `ChatContainer.jsx` - Chat queries

## How to Use

### Development Mode (Vite Dev Server)
1. Start the frontend dev server:
   ```bash
   cd frontend
   npm run dev
   ```
2. The Vite proxy will automatically forward `/api/*` requests to `http://localhost:8000`
3. No configuration needed!

### Production Mode
1. Set the `VITE_API_BASE_URL` environment variable:
   ```bash
   export VITE_API_BASE_URL=http://localhost:8000
   ```
   Or create a `.env` file in the frontend directory:
   ```
   VITE_API_BASE_URL=http://localhost:8000
   ```

2. Build the frontend:
   ```bash
   cd frontend
   npm run build
   ```

3. Serve the built files (using any static file server):
   ```bash
   npm run preview
   # Or use nginx, Apache, etc.
   ```

### Docker/Container Setup
If running in Docker, set the environment variable:
```yaml
environment:
  - VITE_API_BASE_URL=http://backend:8000
```

## Testing

### Quick Test
1. Make sure backend is running:
   ```bash
   docker-compose ps backend
   ```

2. Test backend API directly:
   ```bash
   curl http://localhost:8000/api/dashboard/metrics
   ```

3. Start frontend:
   ```bash
   cd frontend
   npm run dev
   ```

4. Open browser to `http://localhost:3001`

## Troubleshooting

### Error: "Failed to fetch metrics: Service Unavailable"
- **Check 1**: Is backend running?
  ```bash
  docker-compose ps backend
  docker-compose logs backend
  ```

- **Check 2**: Can you access backend directly?
  ```bash
  curl http://localhost:8000/api/dashboard/metrics
  ```

- **Check 3**: Is frontend using correct API URL?
  - Open browser DevTools → Network tab
  - Check the request URL
  - Should be `http://localhost:8000/api/dashboard/metrics` (in production)
  - Or `/api/dashboard/metrics` (in dev with proxy)

### Error: CORS errors
- Backend CORS is configured to allow all origins (`allow_origins=["*"]`)
- If you see CORS errors, check backend logs

### Error: Network error
- Check if backend port (8000) is accessible
- Check firewall settings
- Verify docker-compose port mapping

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `VITE_API_BASE_URL` | `http://localhost:8000` | Backend API base URL |

## Notes
- Vite proxy only works in development mode (`npm run dev`)
- In production builds, you must set `VITE_API_BASE_URL`
- The API config automatically handles URL construction
- All API calls now go through `getApiUrl()` for consistency

