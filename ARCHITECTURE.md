# Procurement Chatbot - Complete Architecture & Code Flow

## Table of Contents
1. [System Overview](#system-overview)
2. [Architecture Diagram](#architecture-diagram)
3. [Request Flow](#request-flow)
4. [File Structure & Purpose](#file-structure--purpose)
5. [Component Interactions](#component-interactions)
6. [Data Flow](#data-flow)

---

## System Overview

The Procurement Chatbot is a full-stack application that allows users to query procurement data using natural language. It uses:
- **Frontend**: React + Vite (ChatGPT-like UI)
- **Backend**: FastAPI (Python)
- **Database**: PostgreSQL (10 tables, 100k rows)
- **Cache**: Redis Stack (semantic caching)
- **Monitoring**: Prometheus + Grafana

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    USER INTERACTION                              │
│  User types query in browser → http://localhost:3001           │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND LAYER                                │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  React App (Vite)                                          │  │
│  │  • ChatContainer.jsx - Main chat UI                        │  │
│  │  • MessageList.jsx - Displays messages                     │  │
│  │  • Message.jsx - Individual message component              │  │
│  │  • MessageInput.jsx - Input field with send button         │  │
│  └───────────────────────┬────────────────────────────────────┘  │
└──────────────────────────┼───────────────────────────────────────┘
                            │ HTTP POST /api/chat/query
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    API GATEWAY (FastAPI)                         │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  main.py                                                  │  │
│  │  • Creates FastAPI app                                    │  │
│  │  • Sets up CORS, middleware                               │  │
│  │  • Registers all routers                                  │  │
│  └───────────────────────┬────────────────────────────────────┘  │
│                           │                                       │
│  ┌────────────────────────▼──────────────────────────────────┐  │
│  │  Middleware Layer                                          │  │
│  │  • error_handler.py - Global exception handling           │  │
│  │  • Correlation ID tracking                                 │  │
│  └───────────────────────┬────────────────────────────────────┘  │
└───────────────────────────┼───────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    ROUTING LAYER                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  routes/chat.py                                           │  │
│  │  • Receives query request                                 │  │
│  │  • Tries OptimizedAgentOrchestrator (if LangChain)       │  │
│  │  • Falls back to OpenAIQueryProcessor                     │  │
│  └───────────────────────┬────────────────────────────────────┘  │
└───────────────────────────┼───────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    AGENTIC PROCESSING LAYER                      │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  OptimizedAgentOrchestrator                               │  │
│  │  1. Input Validation (deterministic)                      │  │
│  │  2. Semantic Cache Check                                  │  │
│  │  3. Classification Agent (gpt-4o-mini)                   │  │
│  │  4. Intent Extraction Agent (gpt-4o-mini, parallel)       │  │
│  │  5. SQL Generation Agent (LangChain + gpt-4o)            │  │
│  │  6. Response Formatting Agent (gpt-4o-mini)              │  │
│  │  7. Cache Storage                                         │  │
│  └───────────────────────┬────────────────────────────────────┘  │
│                           │                                       │
│  ┌────────────────────────▼──────────────────────────────────┐  │
│  │  Database Connection (asyncpg/LangChain)                 │  │
│  │  • Connection pooling                                     │  │
│  │  • Async query execution                                  │  │
│  │  • SQL execution via LangChain agent                      │  │
│  └───────────────────────┬────────────────────────────────────┘  │
└───────────────────────────┼───────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    DATA LAYER                                     │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  PostgreSQL Database                                      │  │
│  │  • 10 tables with 100k rows                              │  │
│  │  • Executes SQL queries                                   │  │
│  │  • Returns results                                        │  │
│  └───────────────────────┬────────────────────────────────────┘  │
└───────────────────────────┼───────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    RESPONSE FLOW                                 │
│  Database Results → JSON Response → Frontend → User              │
└─────────────────────────────────────────────────────────────────┘
```

---

## Request Flow (Step-by-Step)

### 1. User Input
```
User types: "List products with price greater than $100"
Location: frontend/src/components/MessageInput.jsx
```

### 2. Frontend Processing
```
MessageInput.jsx → ChatContainer.jsx
- Captures input
- Calls sendMessage()
- Sends POST to http://localhost:8000/api/chat/query
```

### 3. Backend Receives Request
```
main.py → CORS middleware → Correlation ID middleware
- Adds correlation ID for tracing
- Routes to /api/chat/query endpoint
```

### 4. Query Processing
```
routes/chat.py → process_query()
- Tries OptimizedAgentOrchestrator (if LangChain available)
- Falls back to OpenAIQueryProcessor
- Parses request body
- Extracts query text
```

### 5. Agentic Processing (OptimizedAgentOrchestrator)
```
1. Input Validation (deterministic, no LLM)
2. Cache Check (semantic cache with embeddings)
3. Classification Agent (gpt-4o-mini) - parallel
4. Intent Extraction Agent (gpt-4o-mini with function calling) - parallel
5. SQL Generation Agent (LangChain + gpt-4o)
   - Generates PostgreSQL SQL
   - Executes via LangChain SQL agent
   - Returns results
6. Response Formatting Agent (gpt-4o-mini)
7. Cache Storage (semantic cache)
```

### 6. Fallback Processing (OpenAIQueryProcessor)
```
If LangChain unavailable:
- Uses OpenAI directly for SQL generation
- Executes SQL via asyncpg connection pool
- Formats response with OpenAI
```

### 7. Response Formatting
```
chat.py returns QueryResponse:
- Creates response string
- Returns QueryResponse model
- JSON serialization
```

### 8. Frontend Display
```
Frontend receives JSON:
- Updates message list
- Displays formatted response
- Shows typing indicator during processing
```

---

## File Structure & Purpose

### Frontend Files

#### `/frontend/package.json`
**Purpose**: Node.js dependencies and scripts
- Defines React, Vite dependencies
- Scripts: `dev`, `build`, `preview`

#### `/frontend/vite.config.js`
**Purpose**: Vite build configuration
- Sets dev server port (3001)
- Configures API proxy to backend (8000)
- WebSocket proxy for streaming

#### `/frontend/index.html`
**Purpose**: HTML entry point
- Root div for React app
- Loads main.jsx

#### `/frontend/src/main.jsx`
**Purpose**: React application entry
- Renders App component
- Sets up React root

#### `/frontend/src/App.jsx`
**Purpose**: Main application component
- Wraps ChatContainer
- Top-level component

#### `/frontend/src/components/ChatContainer.jsx`
**Purpose**: Main chat interface controller
- Manages message state
- Handles API calls to backend
- Coordinates MessageList and MessageInput
- **Key Functions**:
  - `sendMessage()` - Sends query to backend API
  - Manages loading states
  - Handles errors

#### `/frontend/src/components/MessageList.jsx`
**Purpose**: Displays chat messages
- Renders list of messages
- Shows typing indicator
- Auto-scrolls to bottom

#### `/frontend/src/components/Message.jsx`
**Purpose**: Individual message component
- Renders user/assistant messages
- Formats message content
- Shows timestamps

#### `/frontend/src/components/MessageInput.jsx`
**Purpose**: Input field for user queries
- Text input with send button
- Handles Enter key
- Disables during loading

---

### Backend Files

#### `/backend/app/main.py`
**Purpose**: FastAPI application entry point
- **Creates FastAPI app instance**
- **Sets up middleware**:
  - CORS (Cross-Origin Resource Sharing)
  - Correlation ID tracking
  - Error handlers
- **Registers routers**:
  - Health checks
  - Chat endpoints
  - Metrics
  - Streaming
- **Lifespan management**:
  - Initializes database pool on startup
  - Cleans up on shutdown

**Key Code Flow**:
```python
1. configure_logging() - Sets up structured logging
2. create_app() - Creates FastAPI instance
3. add_middleware() - CORS, correlation IDs
4. setup_error_handlers() - Global exception handling
5. include_router() - Registers all endpoints
6. lifespan() - Startup/shutdown hooks
```

#### `/backend/app/api/routes/chat.py`
**Purpose**: Chat/query processing endpoint
- **Receives user queries**
- **Classifies query types**:
  - Price-based filters
  - Aggregations (sum, avg, count)
  - Supplier queries
  - Product queries
  - Department queries
- **Executes SQL queries** via asyncpg
- **Returns formatted responses**

**Query Processing Flow**:
```python
1. Receive QueryRequest
2. Extract price/operators from query text
3. Classify query type (price, supplier, product, etc.)
4. Generate appropriate SQL
5. Execute via db_pool
6. Format results
7. Return QueryResponse
```

**Key Functions**:
- `init_simple_handler()` - Initializes database connection pool
- `process_query()` - Main query processing logic

#### `/backend/app/api/routes/health.py`
**Purpose**: Health check endpoints
- `/api/health` - Full system health
- `/api/health/liveness` - Is service alive?
- `/api/health/readiness` - Ready to accept requests?

**Checks**:
- Redis connectivity
- Database connectivity
- mCP server status
- LLM API availability
- System resources (CPU, memory)

#### `/backend/app/api/routes/metrics.py`
**Purpose**: Prometheus metrics endpoint
- `/api/metrics` - Exposes Prometheus metrics
- Used by Prometheus scraper

#### `/backend/app/api/routes/streaming.py`
**Purpose**: WebSocket streaming endpoint
- `/api/stream/ws` - WebSocket connection
- Handles real-time streaming for long queries
- Manages connection lifecycle

#### `/backend/app/api/middleware/error_handler.py`
**Purpose**: Global error handling
- Catches all exceptions
- Converts to user-friendly messages
- Logs errors with context
- Returns appropriate HTTP status codes

**Error Flow**:
```python
Exception raised → error_handler.py → 
  - Categorizes error type
  - Logs with correlation ID
  - Formats user-friendly message
  - Returns JSON response
```

#### `/backend/app/core/exceptions.py`
**Purpose**: Custom exception hierarchy
- `ProcurementChatbotException` - Base exception
- `DatabaseError` - DB connection/query errors
- `LLMError` - LLM API errors
- `CalculationError` - Math calculation errors
- `ValidationError` - Input validation errors
- `MCPError` - mCP server errors
- `DataQualityError` - Data quality issues

**Why**: Provides structured error handling with context

#### `/backend/app/core/logging_config.py`
**Purpose**: Structured logging setup
- Configures structlog
- JSON output format
- Correlation ID propagation
- Context-aware logging

#### `/backend/app/core/metrics.py`
**Purpose**: Prometheus metrics collection
- Query performance metrics
- Calculation accuracy metrics
- System health metrics
- LLM usage metrics
- Cache performance metrics

**Metrics Collected**:
- `query_latency_seconds` - Query processing time
- `query_total` - Total queries processed
- `calculation_errors_total` - Calculation errors
- `llm_api_calls_total` - LLM API calls
- `cache_hits_total` - Cache hits

#### `/backend/app/core/config.py`
**Purpose**: Application configuration
- Loads from environment variables
- Settings for LLM, database, cache
- Uses pydantic-settings for validation

#### `/backend/app/core/cache_config.py`
**Purpose**: Cache-specific configuration
- Redis connection settings
- Semantic cache parameters
- TTL configurations per query type

#### `/backend/app/services/cache/semantic_cache.py`
**Purpose**: Semantic caching implementation
- Uses Redis with vector similarity search
- Stores LLM responses with embeddings
- Finds similar queries (cosine similarity)
- **Key Functions**:
  - `get()` - Retrieves cached response by similarity
  - `set()` - Stores response with embedding
  - `invalidate()` - Clears cache entries

**How It Works**:
```python
1. User query → Generate embedding
2. Search Redis for similar embeddings
3. If similarity > threshold → Return cached response
4. If not found → Call LLM, cache result
```

#### `/backend/app/services/cache/cache_manager.py`
**Purpose**: Cache management layer
- TTL management per query type
- Cache statistics tracking
- Cache warming
- Invalidation strategies

#### `/backend/app/services/llm_service.py`
**Purpose**: LLM integration with caching
- OpenAI API client
- Embedding generation
- Semantic cache integration
- Error handling and retries

**Flow**:
```python
1. Check semantic cache
2. If cache hit → Return cached response
3. If cache miss → Call OpenAI API
4. Generate embedding
5. Store in cache
6. Return response
```

#### `/backend/app/services/query_router.py`
**Purpose**: Query routing and orchestration
- Classifies queries
- Routes to appropriate handlers
- Integrates caching, error handling, metrics
- Supports streaming

#### `/backend/app/services/error_recovery.py`
**Purpose**: Error recovery strategies
- Retry logic with exponential backoff
- Circuit breaker pattern
- Fallback mechanisms
- Graceful degradation

#### `/backend/app/services/streaming/sql_streamer.py`
**Purpose**: SQL query streaming
- Streams large result sets row-by-row
- Memory-efficient processing
- Progress callbacks

#### `/backend/app/utils/logger.py`
**Purpose**: Logging utilities
- Performance logging decorators
- Calculation result logging
- Error logging with context

---

### Database Files

#### `/backend/database/schema.sql`
**Purpose**: Database schema definition
- Creates 10 tables
- Defines relationships (foreign keys)
- Creates indexes
- Sets up triggers

#### `/backend/database/populate_data.sql`
**Purpose**: Sample data generation
- 10,000 rows per table
- Realistic procurement data
- Generated via Python script

---

## Component Interactions

### 1. Frontend → Backend Communication

```
User Input
    ↓
MessageInput.jsx
    ↓
ChatContainer.jsx.sendMessage()
    ↓
HTTP POST /api/chat/query
    ↓
FastAPI (main.py)
    ↓
CORS Middleware
    ↓
Correlation ID Middleware
    ↓
routes/chat.py.process_query()
    ↓
Query Classification
    ↓
SQL Generation
    ↓
Database Query (asyncpg)
    ↓
PostgreSQL
    ↓
Results
    ↓
JSON Response
    ↓
Frontend Display
```

### 2. Error Handling Flow

```
Exception occurs
    ↓
error_handler.py.handle_exception()
    ↓
Categorize error type
    ↓
Log with correlation ID
    ↓
Format user-friendly message
    ↓
Return JSON error response
    ↓
Frontend displays error
```

### 3. Caching Flow (When LLM is integrated)

```
User Query
    ↓
Generate embedding
    ↓
semantic_cache.py.get()
    ↓
Search Redis for similar embeddings
    ↓
If similarity > 0.85:
    → Return cached response
Else:
    → Call LLM
    → Generate embedding
    → semantic_cache.py.set()
    → Return response
```

### 4. Metrics Collection Flow

```
Query processed
    ↓
metrics.py.MetricsCollector.record_query()
    ↓
Update Prometheus metrics
    ↓
Exposed at /api/metrics
    ↓
Prometheus scrapes
    ↓
Grafana visualizes
```

---

## Data Flow Examples

### Example 1: Price-Based Query

```
1. User: "List products with price > $100"
2. Frontend: POST /api/chat/query {"query": "List products..."}
3. Backend: chat.py extracts price=100, operator=">"
4. SQL: SELECT * FROM products WHERE list_price >= 100
5. Database: Returns 50 products
6. Backend: Formats as markdown list
7. Frontend: Displays formatted list
```

### Example 2: Aggregation Query

```
1. User: "What's the total spend?"
2. Frontend: POST /api/chat/query
3. Backend: Classifies as "total/spend" query
4. SQL: SELECT SUM(total_amount) FROM purchase_orders
5. Database: Returns 250687073.56
6. Backend: Formats as "$250,687,073.56"
7. Frontend: Displays formatted amount
```

### Example 3: Supplier Query

```
1. User: "Show top suppliers"
2. Backend: Classifies as "supplier" query
3. SQL: SELECT s.company_name, SUM(po.total_amount) 
        FROM suppliers s 
        JOIN purchase_orders po ON s.supplier_id = po.supplier_id
        GROUP BY s.supplier_id
        ORDER BY SUM(po.total_amount) DESC
        LIMIT 5
4. Database: Returns top 5 suppliers
5. Backend: Formats as numbered list
6. Frontend: Displays list
```

---

## Key Design Decisions

### 1. Why Semantic Caching?
- **Problem**: Similar queries shouldn't call LLM repeatedly
- **Solution**: Vector similarity search finds semantically similar queries
- **Benefit**: Faster responses, lower costs

### 2. Why SQL-Based Calculations?
- **Problem**: LLMs make calculation errors
- **Solution**: All math done in PostgreSQL
- **Benefit**: 100% accurate results

### 3. Why Structured Logging?
- **Problem**: Need to trace requests across services
- **Solution**: JSON logs with correlation IDs
- **Benefit**: Easy debugging and monitoring

### 4. Why Error Taxonomy?
- **Problem**: Generic errors don't help debugging
- **Solution**: Specific exception types with context
- **Benefit**: Better error messages and recovery

### 5. Why Streaming?
- **Problem**: Large queries block UI
- **Solution**: WebSocket streaming for long operations
- **Benefit**: Better UX, progress indicators

---

## File Dependency Graph

```
main.py
  ├── config.py
  ├── logging_config.py
  ├── error_handler.py
  └── routes/
      ├── chat.py
      │   └── asyncpg → PostgreSQL
      ├── health.py
      │   └── checks Redis, DB, LLM
      ├── metrics.py
      │   └── prometheus_client
      └── streaming.py
          └── websockets

services/
  ├── cache/
  │   ├── semantic_cache.py → Redis
  │   └── cache_manager.py
  ├── llm_service.py → OpenAI API
  ├── query_router.py
  └── error_recovery.py

core/
  ├── exceptions.py
  ├── metrics.py
  └── cache_config.py
```

---

## Environment Variables Flow

```
.env file
    ↓
config.py (pydantic-settings)
    ↓
Loaded at startup
    ↓
Available throughout app
    ↓
Used by:
  - Database connections
  - Redis connections
  - LLM API keys
  - Cache settings
```

---

## Summary

**Frontend**: React app that sends queries and displays results
**Backend**: FastAPI that processes queries, executes SQL, returns results
**Database**: PostgreSQL with procurement data
**Cache**: Redis for semantic caching (when LLM integrated)
**Monitoring**: Prometheus + Grafana for observability

The system is designed to:
1. ✅ Handle natural language queries
2. ✅ Execute accurate calculations in SQL
3. ✅ Cache similar queries
4. ✅ Provide observability
5. ✅ Handle errors gracefully
6. ✅ Stream long operations

