# Running the Chatbot in GitHub Codespaces

## Prerequisites in Codespaces

GitHub Codespaces has Docker pre-installed, so you can run docker-compose directly.

## Step 1: Clone/Open Repository in Codespaces

If you haven't already:
1. Go to your GitHub repository: https://github.com/Kpriyaaj/krishnapriyachilka
2. Click "Code" → "Codespaces" → "Create codespace on master"
3. Wait for the codespace to start

## Step 2: Create Environment File

Create the `.env` file in the `backend` directory:

```bash
cd backend
cat > .env << 'EOF'
OPENAI_API_KEY=your_openai_api_key_here
LLM_MODEL=gpt-4
DATABASE_URL=postgresql://procurement_user:procurement_pass@postgres:5432/procurement_db
REDIS_HOST=redis-stack
REDIS_PORT=6379
REDIS_DB=0
SEMANTIC_SIMILARITY_THRESHOLD=0.85
CACHE_DEFAULT_TTL=3600
EOF
```

**Important:** Replace `your_openai_api_key_here` with your actual OpenAI API key.

Alternatively, you can use GitHub Secrets and reference them in Codespaces settings.

## Step 3: Start Docker Services

**YES, run Docker commands in Codespaces!** Codespaces supports Docker.

```bash
# From the root directory of the project
docker-compose up -d postgres redis redis-stack
```

Wait for services to be healthy (about 30 seconds).

## Step 4: Start Backend (Option A: Docker)

```bash
# Start backend in Docker
docker-compose up -d backend

# Or to see logs in real-time:
docker-compose up backend
```

## Step 4: Start Backend (Option B: Local - Alternative)

If you prefer to run backend locally in Codespaces:

```bash
cd backend

# Install Python dependencies
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Start backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Note:** For local backend, you'll need to add ports back to docker-compose.yml for postgres (5434:5432) and redis-stack (6379:6379) so the local backend can connect.

## Step 5: Start Frontend

In a **new terminal** (Codespaces allows multiple terminals):

```bash
cd frontend

# Install dependencies (first time only)
npm install

# Start frontend dev server
npm run dev
```

## Step 6: Access the Application

Codespaces will automatically forward ports. You'll see URLs like:

- **Frontend**: `https://your-codespace-url.preview.app.github.dev` (port 3001)
- **Backend API**: `https://your-codespace-url-8000.preview.app.github.dev` (port 8000)

Click on the port forwarding notification or go to "Ports" tab in Codespaces to see the forwarded URLs.

## Useful Commands

### Check Service Status
```bash
docker-compose ps
```

### View Logs
```bash
# Backend logs
docker-compose logs -f backend

# Database logs
docker-compose logs -f postgres

# All services
docker-compose logs -f
```

### Stop Services
```bash
docker-compose down
```

### Restart Services
```bash
docker-compose restart backend
```

### Check Backend Health
```bash
curl http://localhost:8000/api/health
```

## Troubleshooting

### Docker not available
If Docker isn't working, restart the Codespace:
1. Click on your profile → Codespaces
2. Click the three dots next to your codespace
3. Select "Restart"

### Port conflicts
If ports are already in use:
```bash
# Check what's using the ports
sudo lsof -i :8000
sudo lsof -i :3001

# Stop conflicting services or change ports in docker-compose.yml
```

### Backend can't connect to database
Make sure services are healthy:
```bash
docker-compose ps
# All services should show "healthy" status
```

### Environment variables not loading
Make sure `.env` file is in `backend/.env` and has correct permissions:
```bash
ls -la backend/.env
```

## Quick Start (All-in-One)

Once you have the `.env` file set up:

```bash
# Terminal 1: Start all Docker services
docker-compose up -d

# Terminal 2: Start frontend
cd frontend && npm install && npm run dev
```

That's it! The backend will start automatically via docker-compose.

