# Complete File Reference Guide

## Quick File Lookup

### Frontend Files

| File | Purpose | Key Functions/Components |
|------|---------|--------------------------|
| `frontend/package.json` | Dependencies | React, Vite config |
| `frontend/vite.config.js` | Build config | Dev server, API proxy |
| `frontend/index.html` | HTML entry | Root div |
| `frontend/src/main.jsx` | React entry | Renders App |
| `frontend/src/App.jsx` | Root component | Wraps ChatContainer |
| `frontend/src/components/ChatContainer.jsx` | Main chat logic | `sendMessage()`, API calls |
| `frontend/src/components/MessageList.jsx` | Message display | Renders messages |
| `frontend/src/components/Message.jsx` | Message component | Formats message |
| `frontend/src/components/MessageInput.jsx` | Input field | Captures user input |

### Backend Core Files

| File | Purpose | Key Functions |
|------|---------|---------------|
| `backend/app/main.py` | FastAPI app | `create_app()`, `lifespan()` |
| `backend/app/core/config.py` | Configuration | Settings loading |
| `backend/app/core/cache_config.py` | Cache config | Redis settings |
| `backend/app/core/exceptions.py` | Error types | Exception hierarchy |
| `backend/app/core/logging_config.py` | Logging setup | `configure_logging()` |
| `backend/app/core/metrics.py` | Metrics | `MetricsCollector` |

### Backend API Files

| File | Purpose | Endpoints |
|------|---------|-----------|
| `backend/app/api/routes/chat.py` | Query processing | `POST /api/chat/query` |
| `backend/app/api/routes/health.py` | Health checks | `GET /api/health/*` |
| `backend/app/api/routes/metrics.py` | Metrics | `GET /api/metrics` |
| `backend/app/api/routes/streaming.py` | WebSocket | `WS /api/stream/ws` |
| `backend/app/api/middleware/error_handler.py` | Error handling | Global handler |

### Backend Service Files

| File | Purpose | Key Features |
|------|---------|--------------|
| `backend/app/services/cache/semantic_cache.py` | Semantic cache | Vector similarity |
| `backend/app/services/cache/cache_manager.py` | Cache management | TTL, stats |
| `backend/app/services/llm_service.py` | LLM integration | OpenAI API |
| `backend/app/services/query_router.py` | Query routing | Classification |
| `backend/app/services/error_recovery.py` | Error recovery | Retry, circuit breaker |
| `backend/app/services/streaming/sql_streamer.py` | SQL streaming | Row-by-row |

### Database Files

| File | Purpose |
|------|---------|
| `backend/database/schema.sql` | Table definitions |
| `backend/database/populate_data.sql` | Sample data |
| `backend/database/generate_er_diagram.py` | ER diagram generator |

### Configuration Files

| File | Purpose |
|------|---------|
| `docker-compose.yml` | Docker services |
| `backend/.env` | Environment variables |
| `backend/requirements.txt` | Python dependencies |
| `backend/Dockerfile` | Backend container |

---

## Detailed File Explanations

### Frontend

#### `frontend/src/components/ChatContainer.jsx`
**Purpose**: Main chat interface controller

**State Management**:
- `messages`: Array of message objects
- `isLoading`: Boolean for loading state

**Key Functions**:
```javascript
sendMessage(content) {
  1. Add user message to state
  2. Set loading = true
  3. Fetch from API
  4. Handle response/error
  5. Add assistant message
  6. Set loading = false
}
```

**API Integration**:
- Endpoint: `http://localhost:8000/api/chat/query`
- Method: POST
- Body: `{query: string, context: object}`

---

### Backend

#### `backend/app/main.py`
**Purpose**: FastAPI application entry point

**Initialization Flow**:
```python
1. configure_logging() - Set up structured logging
2. FastAPI() - Create app instance
3. CORSMiddleware - Allow frontend requests
4. Correlation ID middleware - Track requests
5. setup_error_handlers() - Global exception handling
6. include_router() - Register all endpoints
7. lifespan() - Startup/shutdown hooks
```

**Lifespan Events**:
- **Startup**: Initialize database pool, health checker
- **Shutdown**: Clean up connections

#### `backend/app/api/routes/chat.py`
**Purpose**: Query processing endpoint

**Query Processing Logic**:
```python
1. Extract query text
2. Parse for price/operators (regex)
3. Classify query type:
   - Price-based → SQL filter
   - Aggregation → SQL calculation
   - Supplier → SQL join
   - Product → SQL query
4. Generate SQL
5. Execute via asyncpg
6. Format results
7. Return response
```

**Database Connection**:
- Uses asyncpg connection pool
- Pool initialized at startup
- Acquires connection per request
- Returns connection after use

#### `backend/app/services/cache/semantic_cache.py`
**Purpose**: Semantic similarity caching

**How It Works**:
1. Query → Generate embedding (OpenAI)
2. Search Redis for similar embeddings
3. Cosine similarity calculation
4. If similarity > threshold → Return cached
5. If not → Call LLM, cache result

**Redis Structure**:
- Key: `cache:llm:<hash>`
- Fields: `embedding`, `query_text`, `response`, `metadata`
- Index: RediSearch for vector similarity

---

## Code Flow Diagrams

### Simple Query Flow

```
User Input
    │
    ▼
MessageInput.jsx (capture)
    │
    ▼
ChatContainer.jsx (sendMessage)
    │
    ▼
HTTP POST /api/chat/query
    │
    ▼
main.py (FastAPI receives)
    │
    ▼
CORS Middleware
    │
    ▼
Correlation ID Middleware
    │
    ▼
chat.py (process_query)
    │
    ▼
Query Classification
    │
    ▼
SQL Generation
    │
    ▼
asyncpg → PostgreSQL
    │
    ▼
Results Formatting
    │
    ▼
JSON Response
    │
    ▼
Frontend Display
```

### Error Flow

```
Exception occurs
    │
    ▼
error_handler.py (catches)
    │
    ▼
Categorize error type
    │
    ▼
Log with correlation ID
    │
    ▼
Format user message
    │
    ▼
Return HTTP error
    │
    ▼
Frontend displays error
```

### Caching Flow (Future)

```
Query received
    │
    ▼
Generate embedding
    │
    ▼
semantic_cache.get()
    │
    ├─→ Cache Hit → Return cached
    │
    └─→ Cache Miss
         │
         ▼
    Call LLM
         │
         ▼
    Cache result
         │
         ▼
    Return response
```

---

## Key Design Patterns

### 1. Middleware Pattern
**Files**: `main.py`, `error_handler.py`
- Request processing pipeline
- Each middleware transforms request/response

### 2. Repository Pattern
**Files**: `chat.py` (database access)
- Abstracts database operations
- Connection pooling

### 3. Strategy Pattern
**Files**: `chat.py` (query classification)
- Different handlers for different query types
- Extensible for new query types

### 4. Observer Pattern
**Files**: `metrics.py`
- Metrics collection on events
- Prometheus integration

### 5. Circuit Breaker Pattern
**Files**: `error_recovery.py`
- Prevents cascading failures
- Automatic recovery

---

## Environment Variables Usage

```
.env file
    │
    ▼
config.py (pydantic-settings loads)
    │
    ▼
Available as:
  - settings.openai_api_key
  - settings.database_url
  - cache_config.redis_host
    │
    ▼
Used by:
  - Database connections
  - Redis connections
  - LLM service
  - Cache configuration
```

---

## Database Schema Usage

```
schema.sql (defines structure)
    │
    ▼
PostgreSQL creates tables
    │
    ▼
populate_data.sql (adds data)
    │
    ▼
10 tables × 10,000 rows = 100k rows
    │
    ▼
Queried by:
  - chat.py (direct SQL)
  - Future: mCP server
```

---

## Summary

**Frontend**: React app that sends queries and displays results
**Backend**: FastAPI that processes queries and executes SQL
**Database**: PostgreSQL with procurement data
**Cache**: Redis for semantic caching (ready, needs LLM integration)
**Monitoring**: Prometheus + Grafana for observability

Each file has a specific purpose in the overall architecture, working together to provide a complete procurement chatbot solution.

