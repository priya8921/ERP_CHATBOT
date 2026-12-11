# Detailed Code Flow - Procurement Chatbot

## Complete Request-Response Cycle

### Phase 1: User Interaction (Frontend)

#### Step 1.1: User Types Query
**File**: `frontend/src/components/MessageInput.jsx`
```javascript
User types: "List products with price > $100"
    ↓
onChange event updates state
    ↓
User presses Enter or clicks Send
    ↓
handleSubmit() called
```

#### Step 1.2: Message Sent to Container
**File**: `frontend/src/components/ChatContainer.jsx`
```javascript
sendMessage(content) {
    1. Add user message to state
    2. Set isLoading = true
    3. Show typing indicator
    4. Call fetch('http://localhost:8000/api/chat/query', {
         method: 'POST',
         body: JSON.stringify({query: content})
       })
    5. Wait for response
    6. Add assistant message to state
    7. Set isLoading = false
}
```

---

### Phase 2: Network Request

#### Step 2.1: HTTP Request
```
POST http://localhost:8000/api/chat/query
Headers:
  Content-Type: application/json
  X-Correlation-ID: <generated-uuid>
Body:
  {
    "query": "List products with price > $100",
    "context": {}
  }
```

---

### Phase 3: Backend Reception (FastAPI)

#### Step 3.1: Request Enters FastAPI
**File**: `backend/app/main.py`
```python
@app.post("/api/chat/query")  # Registered route
    ↓
CORS Middleware checks origin
    ↓
Correlation ID Middleware:
  - Generates/reads X-Correlation-ID
  - Sets in request.state
  - Sets in logging context
    ↓
Routes to chat.py
```

#### Step 3.2: Error Handler Setup
**File**: `backend/app/api/middleware/error_handler.py`
- Wraps all endpoints
- Catches exceptions
- Formats error responses
- Logs with correlation ID

---

### Phase 4: Query Processing (Agentic Architecture)

#### Step 4.1: Endpoint Handler - Orchestrator Selection
**File**: `backend/app/api/routes/chat.py`
```python
@router.post("/query")
async def process_query(
    request: QueryRequest,
    processor: OpenAIQueryProcessor = Depends(get_query_processor),
    orchestrator: Optional[OptimizedAgentOrchestrator] = Depends(get_orchestrator)
):
    # 1. Get correlation ID for tracing
    correlation_id = getattr(http_request.state, 'correlation_id', None)
    
    # 2. Build context from request
    context = {
        "department": request.context.get("department") if request.context else None,
        "business_unit": request.context.get("business_unit") if request.context else None,
        "previous_queries": request.context.get("previous_queries", []) if request.context else []
    }
    
    # 3. Try orchestrator first (if LangChain available)
    if orchestrator:
        result = await orchestrator.process_query(
            query=request.query,
            context=context
        )
    else:
        # Fallback to OpenAIQueryProcessor
        result = await processor.process_query(
            user_query=request.query,
            context=context
        )
    
    # 4. Record metrics
    query_total.labels(
        query_type=result.get('query_type', 'unknown'),
        status='success' if result['success'] else 'error'
    ).inc()
    
    # 5. Return QueryResponse
    return QueryResponse(
        response=result['response'],
        query_type=result.get('query_type', 'general'),
        sql_executed=result.get('sql_executed'),
        row_count=result.get('row_count', 0),
        cached=result.get('cached', False),
        tokens_used=result.get('tokens_used', 0)
    )
```

#### Step 4.2: OptimizedAgentOrchestrator Flow (if available)
**File**: `backend/app/services/orchestrator.py`
```python
async def process_query(self, query: str, context: Dict) -> Dict:
    # STEP 1: Input Validation (deterministic, no LLM)
    validated_query = self._validate_input(query)
    
    # STEP 2: Check semantic cache FIRST
    if self.cache:
        embedding = await self._get_embedding(validated_query)
        cached_result = await self.cache.get(embedding, context)
        if cached_result:
            return {"response": cached_result["response"], "cached": True}
    
    # STEP 3 & 4: Classification + Intent Extraction (PARALLEL)
    classification_task = self.classification_agent.process(validated_query, context)
    intent_task = self.intent_agent.process(validated_query, context)
    query_type, intent = await asyncio.gather(classification_task, intent_task)
    
    # STEP 5: SQL Generation (LangChain SQL Agent)
    sql_result = await self.sql_agent.process(validated_query, intent, context)
    
    # STEP 6: Format Response (gpt-4o-mini)
    formatted_response = await self.formatting_agent.process(
        validated_query,
        sql_result.get("results"),
        sql_result.get("sql"),
        context
    )
    
    # STEP 7: Cache result
    if self.cache:
        await self.cache.set(...)
    
    return {
        "response": formatted_response,
        "query_type": query_type,
        "sql_executed": sql_result.get("sql"),
        "cached": False,
        "success": True
    }
```

#### Step 4.3: OpenAIQueryProcessor Flow (fallback)
**File**: `backend/app/services/text_to_sql.py`
```python
async def process_query(self, user_query: str, context: Dict) -> Dict:
    # 1. Check cache
    cached = await self.cache.get(...)
    if cached:
        return {"response": cached["response"], "cached": True}
    
    # 2. Generate SQL using OpenAI
    sql_result = await self.text_to_sql.generate_sql(user_query, context)
    
    # 3. Execute SQL
    results = await self.db_pool.fetch(sql_result["sql"])
    
    # 4. Format results using OpenAI
    formatted = await self.result_formatter.format(user_query, results, sql_result["sql"])
    
    # 5. Cache result
    await self.cache.set(...)
    
    return {
        "response": formatted,
        "sql_executed": sql_result["sql"],
        "cached": False
    }
    # True
    
    # 4. Classify query
    if price_threshold and has_greater_than and "product" in query_lower:
        # This is a price-based product query
```

#### Step 4.2: Database Connection
**File**: `backend/app/api/routes/chat.py`
```python
# Database pool initialized at startup
if db_pool:
    async with db_pool.acquire() as conn:
        # Connection acquired from pool
        # Execute query
```

#### Step 4.3: SQL Generation
**File**: `backend/app/api/routes/chat.py`
```python
# Generate SQL based on query type
comparison = ">=" if has_greater_than else "<="
sql = f"""
    SELECT product_code, product_name, list_price, 
           standard_cost, status
    FROM products
    WHERE list_price {comparison} {price_threshold}
    ORDER BY list_price DESC
    LIMIT 50
"""
# Result: WHERE list_price >= 100.0
```

#### Step 4.4: SQL Execution
**File**: `backend/app/api/routes/chat.py` + `asyncpg`
```python
results = await conn.fetch(sql)
# Returns list of asyncpg.Record objects
# Each record has: product_code, product_name, list_price, etc.
```

---

### Phase 5: Database Processing

#### Step 5.1: PostgreSQL Query Execution
**Database**: PostgreSQL
```sql
SELECT product_code, product_name, list_price, 
       standard_cost, status
FROM products
WHERE list_price >= 100.0
ORDER BY list_price DESC
LIMIT 50;
```

**Process**:
1. Parser validates SQL
2. Planner creates execution plan
3. Executor scans products table
4. Applies WHERE filter (list_price >= 100)
5. Sorts by list_price DESC
6. Limits to 50 rows
7. Returns results

#### Step 5.2: Results Returned
```python
# Results format:
[
  Record(product_code='PRD006507', product_name='Monitor Pro 6', 
         list_price=1499.73, ...),
  Record(product_code='PRD009241', product_name='Folder Standard 40', 
         list_price=1499.72, ...),
  ...
]
```

---

### Phase 6: Response Formatting

#### Step 6.1: Format Results
**File**: `backend/app/api/routes/chat.py`
```python
response = f"**Products with price greater than or equal to ${price_threshold:,.2f}:**\n\n"
for i, row in enumerate(results, 1):
    response += f"{i}. {row['product_name']} ({row['product_code']}) - ${row['list_price']:,.2f}\n"
response += f"\n*Found {len(results)} products*"
```

#### Step 6.2: Create Response Model
**File**: `backend/app/api/routes/chat.py`
```python
return QueryResponse(
    response=response,  # Formatted string
    query_type="general",
    correlation_id=request.state.correlation_id,
    duration_seconds=None
)
```

#### Step 6.3: JSON Serialization
**FastAPI automatically**:
- Converts QueryResponse to JSON
- Adds HTTP headers
- Sets status code (200)

---

### Phase 7: Response Transmission

#### Step 7.1: HTTP Response
```
HTTP/1.1 200 OK
Content-Type: application/json
X-Correlation-ID: <uuid>

{
  "response": "**Products with price...**",
  "query_type": "general",
  "correlation_id": "<uuid>",
  "duration_seconds": null
}
```

---

### Phase 8: Frontend Processing

#### Step 8.1: Receive Response
**File**: `frontend/src/components/ChatContainer.jsx`
```javascript
const data = await response.json()
// {
//   response: "**Products with price...**",
//   query_type: "general",
//   ...
// }
```

#### Step 8.2: Update State
**File**: `frontend/src/components/ChatContainer.jsx`
```javascript
const assistantMessage = {
  id: Date.now() + 1,
  role: 'assistant',
  content: data.response,  // The formatted response
  timestamp: new Date()
}
setMessages(prev => [...prev, assistantMessage])
setIsLoading(false)
```

#### Step 8.3: Render Message
**File**: `frontend/src/components/MessageList.jsx`
```javascript
<Message message={assistantMessage} />
    ↓
Message.jsx renders:
  - Message bubble
  - Content (with markdown formatting)
  - Timestamp
```

#### Step 8.4: Display to User
- Message appears in chat
- Formatted with markdown
- Auto-scrolls to show new message

---

## Error Flow Example

### When Database Connection Fails

```
1. process_query() tries to acquire connection
2. db_pool.acquire() raises exception
3. Exception caught by try/except
4. error_handler.py.handle_exception() called
5. Error categorized as DatabaseError
6. Logged with correlation ID
7. User-friendly message: "Database temporarily unavailable"
8. HTTP 503 returned
9. Frontend displays error message
```

---

## Caching Flow (When LLM Integrated)

### Cache Hit Scenario

```
1. User: "What's the total spend?"
2. Generate embedding for query
3. semantic_cache.py.get(embedding)
4. Search Redis for similar embeddings
5. Find match with similarity 0.92 (> 0.85 threshold)
6. Return cached response immediately
7. No LLM call needed
```

### Cache Miss Scenario

```
1. User: "What's the total procurement spending?"
2. Generate embedding
3. semantic_cache.py.get(embedding)
4. No similar match found (similarity < 0.85)
5. Call LLM API
6. Get response
7. Generate embedding for response
8. semantic_cache.py.set(embedding, response)
9. Return response
```

---

## Metrics Collection Flow

### During Query Processing

```
1. Query received
2. metrics.py.MetricsCollector.record_query() called
3. Updates:
   - query_latency_seconds histogram
   - query_total counter
4. Query completes
5. Updates status (success/error)
6. Metrics exposed at /api/metrics
7. Prometheus scrapes every 15s
8. Grafana displays in dashboard
```

---

## File-by-File Purpose Summary

### Frontend
- **MessageInput.jsx**: Captures user input
- **ChatContainer.jsx**: Orchestrates chat, makes API calls
- **MessageList.jsx**: Displays message history
- **Message.jsx**: Renders individual messages
- **App.jsx**: Root component
- **main.jsx**: React entry point

### Backend Core
- **main.py**: Application setup, middleware, routing
- **config.py**: Configuration management
- **exceptions.py**: Error type definitions
- **logging_config.py**: Logging setup
- **metrics.py**: Metrics collection

### Backend API
- **chat.py**: Query processing endpoint
- **health.py**: Health check endpoints
- **metrics.py**: Prometheus metrics endpoint
- **streaming.py**: WebSocket streaming
- **error_handler.py**: Global error handling

### Backend Services
- **semantic_cache.py**: Vector similarity caching
- **cache_manager.py**: Cache management
- **llm_service.py**: LLM integration (when configured)
- **query_router.py**: Query routing (advanced)
- **error_recovery.py**: Retry logic, circuit breakers
- **sql_streamer.py**: Streaming SQL results

### Database
- **schema.sql**: Table definitions
- **populate_data.sql**: Sample data

---

## Key Design Patterns Used

1. **Dependency Injection**: Services passed to handlers
2. **Middleware Pattern**: Request/response processing
3. **Repository Pattern**: Database abstraction (via asyncpg)
4. **Strategy Pattern**: Different query handlers
5. **Observer Pattern**: Metrics collection
6. **Circuit Breaker**: Error recovery
7. **Connection Pooling**: Database connections

---

## Data Transformation Pipeline

```
User Query (Natural Language)
    ↓
Query Text Extraction
    ↓
Price/Operator Extraction (Regex)
    ↓
Query Classification (Keyword matching)
    ↓
SQL Generation (String formatting)
    ↓
SQL Execution (asyncpg)
    ↓
Database Results (Records)
    ↓
Response Formatting (String building)
    ↓
JSON Response (FastAPI serialization)
    ↓
Frontend Display (React rendering)
```

---

This architecture ensures:
- ✅ Accurate calculations (SQL-based)
- ✅ Fast responses (caching ready)
- ✅ Error resilience (comprehensive handling)
- ✅ Observability (metrics, logging)
- ✅ Scalability (connection pooling, async)

