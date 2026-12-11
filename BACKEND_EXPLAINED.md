# Backend Architecture Explained

## 📋 Table of Contents
1. [Overview](#overview)
2. [Application Structure](#application-structure)
3. [Request Flow](#request-flow)
4. [Core Components](#core-components)
5. [Services](#services)
6. [API Endpoints](#api-endpoints)
7. [Database & Caching](#database--caching)
8. [Key Technologies](#key-technologies)

---

## 🎯 Overview

The backend is a **FastAPI-based Python application** that powers an AI chatbot for procurement and sales data queries. It converts natural language questions into SQL queries, executes them, and returns formatted responses.

### Main Purpose
- **Natural Language to SQL**: Convert user questions into database queries
- **Dashboard Metrics**: Calculate and cache business metrics (spend, sales, savings)
- **Real-time Query Processing**: Handle chat queries with detailed workflow tracking

---

## 🏗️ Application Structure

```
backend/
├── app/
│   ├── main.py                 # Application entry point & lifecycle
│   ├── api/                    # API routes & endpoints
│   │   ├── routes/
│   │   │   ├── chat.py         # Main chat query endpoint
│   │   │   ├── dashboard.py    # Dashboard metrics endpoints
│   │   │   ├── health.py       # Health check endpoints
│   │   │   └── streaming.py    # WebSocket streaming
│   │   └── middleware/         # Error handling middleware
│   ├── core/                   # Core configuration & utilities
│   │   ├── config.py           # Application settings
│   │   ├── logging_config.py   # Structured logging setup
│   │   ├── exceptions.py       # Custom exceptions
│   │   └── metrics.py          # Performance metrics
│   ├── models/                 # Data models (Pydantic schemas)
│   │   └── schemas.py          # Request/Response models
│   ├── services/               # Business logic services
│   │   ├── vanna_processor.py  # Vanna.AI query processor (primary)
│   │   ├── text_to_sql.py      # OpenAI fallback processor
│   │   ├── metrics_calculator.py # Dashboard calculations
│   │   ├── scheduled_tasks.py  # Background tasks
│   │   └── cache/              # Caching services
│   └── utils/                  # Utility functions
└── database/                   # Database scripts & migrations
```

---

## 🔄 Request Flow

### 1. Application Startup (`main.py`)

When the backend starts:

```python
1. Configure logging (structured JSON logs)
2. Create FastAPI app with CORS middleware
3. Initialize database connection pool (asyncpg)
4. Connect to Redis (for caching)
5. Start scheduled tasks (dashboard metrics calculation)
6. Register API routes
```

**Key Lifecycle Events:**
- **Startup**: Creates database pool, connects to Redis, starts background tasks
- **Shutdown**: Closes database pool, stops background tasks

### 2. Chat Query Flow (`/api/chat/query`)

When a user sends a query:

```
User Query
    ↓
[chat.py] POST /api/chat/query
    ↓
Check if Vanna processor is available
    ↓
┌─────────────────┬─────────────────┐
│   Vanna Path    │  Fallback Path   │
│ (Primary)       │  (OpenAI Direct) │
└─────────────────┴─────────────────┘
    ↓                    ↓
[VannaQueryProcessor]  [OpenAIQueryProcessor]
    ↓                    ↓
1. Generate SQL         1. Generate SQL
   (using ChromaDB)        (using schema context)
    ↓                    ↓
2. Validate SQL        2. Validate SQL
    ↓                    ↓
3. Execute SQL         3. Execute SQL
    ↓                    ↓
4. Format Response     4. Format Response
    ↓                    ↓
Return JSON with:
- Answer
- SQL query
- Chain of thought
- Workflow visualization
```

### 3. Dashboard Metrics Flow (`/api/dashboard/metrics`)

```
Request for Dashboard Metrics
    ↓
[dashboard.py] GET /api/dashboard/metrics
    ↓
Check Redis cache
    ↓
┌──────────────┬──────────────┐
│ Cache Hit    │ Cache Miss   │
└──────────────┴──────────────┘
    ↓              ↓
Return cached    [MetricsCalculator]
   data          Calculate:
                 - Total Spend (year)
                 - Total Sales (year)
                 - Total Savings (year)
                    ↓
                 Cache result (1 year TTL)
                    ↓
                 Return metrics
```

---

## 🧩 Core Components

### 1. **main.py** - Application Entry Point

**Responsibilities:**
- Create FastAPI application
- Setup middleware (CORS, correlation IDs)
- Initialize database connection pool
- Start background scheduled tasks
- Register all API routes

**Key Code:**
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    db_pool = await asyncpg.create_pool(...)  # Database pool
    redis_client = Redis.from_url(...)          # Redis cache
    scheduled_task_service = ScheduledTaskService(...)  # Background tasks
    await scheduled_task_service.start()
    
    yield  # Application runs here
    
    # Shutdown
    await scheduled_task_service.stop()
    await db_pool.close()
```

### 2. **chat.py** - Main Query Endpoint

**Responsibilities:**
- Receive natural language queries
- Route to appropriate processor (Vanna or OpenAI)
- Handle errors and fallbacks
- Return formatted responses

**Key Features:**
- **Dependency Injection**: Gets database pool and processors via FastAPI dependencies
- **Fallback Mechanism**: If Vanna fails, automatically falls back to OpenAI
- **Workflow Tracking**: Captures detailed execution steps for visualization

### 3. **vanna_processor.py** - Primary Query Processor

**How It Works:**
1. **Uses Vanna.AI** which combines:
   - **ChromaDB**: Vector database storing schema, DDL, and example queries
   - **OpenAI**: LLM for SQL generation
   - **PostgreSQL**: Direct connection for introspection

2. **Process Flow:**
   ```
   User Query
      ↓
   Vanna searches ChromaDB for relevant context
      ↓
   Constructs prompt with context + query
      ↓
   Calls OpenAI API (1 LLM call)
      ↓
   Extracts SQL from response
      ↓
   Validates SQL (safety checks)
      ↓
   Executes SQL on PostgreSQL
      ↓
   Formats response with workflow details
   ```

3. **Key Methods:**
   - `process_query()`: Main entry point
   - `_validate_sql()`: Safety validation
   - `_execute_sql()`: Execute query safely
   - `_format_response()`: Format results

### 4. **text_to_sql.py** - Fallback Processor

**When Used:**
- Vanna is not installed
- Vanna fails to generate SQL
- SQL validation fails

**How It Works:**
1. Uses OpenAI directly with full schema context
2. Generates SQL in one LLM call
3. Validates and executes SQL
4. Returns formatted response

**Key Difference from Vanna:**
- No vector search (no ChromaDB)
- Uses hardcoded schema context
- More expensive (larger prompts)

### 5. **metrics_calculator.py** - Dashboard Calculations

**Calculates Three Main Metrics:**

#### **Total Spend (Year)**
```sql
SELECT SUM(total_amount) 
FROM invoices 
WHERE EXTRACT(YEAR FROM invoice_date) = 2025
+
SELECT SUM(total_amount) 
FROM purchase_orders 
WHERE EXTRACT(YEAR FROM order_date) = 2025
```

#### **Total Sales (Year)**
```sql
SELECT SUM(total_amount) 
FROM sales_invoices 
WHERE EXTRACT(YEAR FROM invoice_date) = 2025
```

#### **Total Savings (Year)**
For each month:
1. Get current month's average price per product
2. Get same month last year's average price
3. Calculate: `(current_price - last_year_price) * current_volume`
4. Sum across all 12 months

**Key Methods:**
- `calculate_all_metrics_year()`: Main method that calculates all metrics
- Returns detailed calculation descriptions for transparency

### 6. **dashboard.py** - Dashboard API

**Endpoints:**
- `GET /api/dashboard/metrics`: Get all metrics for a year
- `GET /api/dashboard/spend-details`: Detailed spend breakdown
- `GET /api/dashboard/sales-details`: Detailed sales breakdown
- `GET /api/dashboard/savings-details`: Detailed savings breakdown

**Features:**
- **Caching**: Results cached in Redis (1 year TTL)
- **Detailed Breakdowns**: Top products, suppliers, countries, departments
- **Monthly Trends**: All 12 months of data
- **Calculation Descriptions**: Explains how metrics are calculated

---

## 🔧 Services

### 1. **Scheduled Tasks** (`scheduled_tasks.py`)

**Purpose:** Pre-calculate dashboard metrics in the background

**What It Does:**
- Runs daily at scheduled time
- Calculates metrics for current year
- Caches results in Redis
- Reduces API response time

### 2. **Semantic Cache** (`cache/semantic_cache.py`)

**Purpose:** Cache LLM responses based on semantic similarity

**How It Works:**
1. User sends query
2. Search cache for semantically similar queries
3. If similarity > threshold, return cached response
4. Otherwise, process query and cache result

**Benefits:**
- Reduces API costs
- Faster responses
- Handles query variations

### 3. **Error Recovery** (`error_recovery.py`)

**Purpose:** Handle and recover from query errors

**Features:**
- SQL error analysis
- Automatic retry with corrections
- User-friendly error messages

---

## 🌐 API Endpoints

### Chat Endpoints

#### `POST /api/chat/query`
**Purpose:** Process natural language query

**Request:**
```json
{
  "query": "What is our total spend this year?",
  "context": {
    "department": "Procurement",
    "previous_queries": []
  }
}
```

**Response:**
```json
{
  "success": true,
  "answer": "Your total spend for 2025 is $1,234,567.89",
  "sql_query": "SELECT SUM(total_amount) FROM invoices WHERE...",
  "chain_of_thought": [...],
  "workflow": {...}
}
```

### Dashboard Endpoints

#### `GET /api/dashboard/metrics`
**Returns:** Total spend, sales, and savings for current year

#### `GET /api/dashboard/spend-details?year=2025`
**Returns:** Detailed breakdown of spending:
- Top products
- Top suppliers
- Top countries
- Top departments
- Monthly trend (12 months)
- Calculation description

### Health Endpoints

#### `GET /health/live`
**Returns:** Application liveness status

#### `GET /health/ready`
**Returns:** Application readiness (checks DB, Redis, etc.)

---

## 💾 Database & Caching

### Database (PostgreSQL)

**Connection:**
- Uses `asyncpg` for async PostgreSQL connections
- Connection pool: 2-10 connections
- Stored in `app.state.db_pool`

**Key Tables:**
- `suppliers`, `products`, `categories`
- `purchase_orders`, `invoices`, `invoice_items`
- `sales_orders`, `sales_invoices`, `sales_invoice_items`
- `departments`, `employees`, `customers`
- `contracts`

### Caching (Redis)

**Two Types of Caching:**

1. **Dashboard Metrics Cache**
   - Key: `dashboard:metrics:2025`
   - TTL: 1 year
   - Purpose: Fast dashboard loading

2. **Semantic Cache**
   - Key: Hash of query embedding
   - TTL: Configurable (default 1 hour)
   - Purpose: Cache LLM responses

**Redis Connection:**
- Optional (app works without it)
- Falls back gracefully if Redis unavailable

### Vector Database (ChromaDB)

**Purpose:** Store embeddings for Vanna.AI

**What's Stored:**
- Database schema (DDL)
- Example SQL queries
- Documentation
- Training data

**Location:** `backend/chromadb/` directory

**How Vanna Uses It:**
1. User asks question
2. Vanna searches ChromaDB for similar queries/examples
3. Uses retrieved context to generate better SQL

---

## 🛠️ Key Technologies

### Core Framework
- **FastAPI**: Modern Python web framework
- **asyncpg**: Async PostgreSQL driver
- **Pydantic**: Data validation

### AI/ML
- **Vanna.AI**: Text-to-SQL framework
- **OpenAI API**: LLM for SQL generation
- **ChromaDB**: Vector database for embeddings

### Caching & Storage
- **Redis**: In-memory cache
- **PostgreSQL**: Relational database

### Utilities
- **structlog**: Structured logging
- **asyncio**: Async programming

---

## 🔐 Security Features

### SQL Validation
- Prevents dangerous operations (DROP, DELETE, UPDATE without WHERE)
- Whitelist of allowed operations
- Parameterized queries (prevents SQL injection)

### Error Handling
- Graceful fallbacks
- Detailed error logging
- User-friendly error messages

### Configuration
- Environment variables for secrets
- No hardcoded credentials

---

## 📊 Data Flow Example

**Example: "What is our total spend in 2025?"**

```
1. User sends query → Frontend
2. Frontend → POST /api/chat/query
3. chat.py receives request
4. Checks Vanna availability → Available
5. VannaQueryProcessor.process_query():
   a. Searches ChromaDB for similar queries
   b. Constructs prompt with context
   c. Calls OpenAI API
   d. Gets SQL: "SELECT SUM(...) FROM invoices WHERE..."
   e. Validates SQL (safe)
   f. Executes SQL on PostgreSQL
   g. Formats response
6. Returns JSON with answer, SQL, workflow
7. Frontend displays result
```

---

## 🎯 Key Design Patterns

### 1. **Dependency Injection**
- FastAPI dependencies for database pool, processors
- Easy testing and mocking

### 2. **Fallback Strategy**
- Primary: Vanna (with ChromaDB)
- Fallback: OpenAI (direct)
- Ensures reliability

### 3. **Caching Strategy**
- Dashboard metrics: Long TTL (1 year)
- Query results: Semantic similarity caching
- Reduces load and costs

### 4. **Structured Logging**
- JSON logs with correlation IDs
- Easy debugging and monitoring

### 5. **Async/Await**
- Non-blocking I/O
- Better performance
- Handles concurrent requests

---

## 🚀 How to Extend

### Adding a New Query Type
1. Add training data to `train_vanna.py`
2. Retrain Vanna model
3. Test with new queries

### Adding a New Dashboard Metric
1. Add method to `MetricsCalculator`
2. Add endpoint to `dashboard.py`
3. Update frontend to display

### Adding a New Service
1. Create file in `app/services/`
2. Add initialization in `main.py`
3. Use dependency injection in routes

---

## 📝 Summary

The backend is a **well-structured FastAPI application** that:

1. **Converts natural language to SQL** using Vanna.AI (with OpenAI fallback)
2. **Calculates business metrics** for dashboards
3. **Caches results** for performance
4. **Tracks detailed workflows** for transparency
5. **Handles errors gracefully** with fallbacks

**Key Strengths:**
- Modular architecture
- Async/await for performance
- Comprehensive error handling
- Detailed logging
- Flexible caching strategy

**Main Flow:**
```
Query → Vanna/OpenAI → SQL → PostgreSQL → Results → Response
```

This architecture ensures **reliability**, **performance**, and **maintainability** for the procurement chatbot system.

