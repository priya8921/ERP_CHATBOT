# Agentic Flow Architecture - Procurement Chatbot

## Overview

The agentic flow is a multi-agent system where different specialized agents work together to process queries. The system is **fully implemented** and uses OpenAI-powered agents with LangChain for SQL generation.

---

## Current Implementation (Agentic Architecture - ACTIVE)

### Active Flow
```
User Query
    ↓
chat.py → OptimizedAgentOrchestrator (if LangChain available)
    OR
chat.py → OpenAIQueryProcessor (fallback)
    ↓
1. Input Validation (deterministic)
2. Cache Check (semantic cache)
3. Classification Agent (gpt-4o-mini)
4. Intent Extraction Agent (gpt-4o-mini, parallel)
5. SQL Generation Agent (LangChain + gpt-4o)
6. Response Formatting Agent (gpt-4o-mini)
    ↓
Response (with caching)
```

### Agentic Architecture (IMPLEMENTED)
```
User Query
    ↓
Query Classification Agent (LLM)
    ↓
Intent Extraction Agent (LLM)
    ↓
SQL Generation Agent (LLM with function calling)
    ↓
Calculation Engine Agent (SQL/Python)
    ↓
Response Formatting Agent (LLM)
    ↓
Response
```

---

## Complete Agentic Flow

### Phase 1: Query Reception & Validation
**Agent**: Input Validator
**File**: `backend/app/services/query_router.py` → `_validate_query()`

```python
1. Receives user query
2. Validates:
   - Not empty
   - Not too long (< 10,000 chars)
   - Sanitizes input
3. Raises ValidationError if invalid
```

### Phase 2: Query Classification Agent
**Agent**: Query Classifier
**File**: `backend/app/services/query_router.py` → `_classify_query()`

**Current**: Simple keyword matching
**Agentic**: LLM-based classification

```python
# Current (Simple)
if "sum" in query:
    return "math"
elif "forecast" in query:
    return "forecast"

# Agentic (LLM-based)
classification_prompt = f"""
Classify this procurement query into one of these types:
- math: Calculations, aggregations, totals
- forecast: Predictions, trends, future values
- sql: Direct database queries
- general: General questions about data
- filter: Filtering products/suppliers by criteria

Query: "{query}"

Respond with ONLY the type (math/forecast/sql/general/filter)
"""

response = await llm_service.chat([{
    "role": "system",
    "content": "You are a query classification agent."
}, {
    "role": "user",
    "content": classification_prompt
}])

query_type = response.strip().lower()
```

**Output**: Query type (math, forecast, sql, general, filter)

### Phase 3: Intent Extraction Agent
**Agent**: IntentExtractionAgent
**File**: `backend/app/services/agents/intent_extraction_agent.py`

**Status**: ✅ IMPLEMENTED - Uses OpenAI function calling with gpt-4o-mini

```python
intent_prompt = f"""
Extract structured intent from this query:
"{query}"

Return JSON with:
- entities: ["product", "supplier", "department"]
- filters: {{"price": ">100", "status": "active"}}
- aggregations: ["sum", "avg", "count"]
- time_range: {{"start": "2024-01-01", "end": "2024-12-31"}}
- group_by: ["department", "supplier"]
"""

intent = await llm_service.chat([{
    "role": "system",
    "content": "You are an intent extraction agent. Return only valid JSON."
}, {
    "role": "user",
    "content": intent_prompt
}], response_format={"type": "json_object"})

intent_data = json.loads(intent)
```

**Output**: Structured intent with entities, filters, aggregations

### Phase 4: SQL Generation Agent
**Agent**: SQL Generator
**File**: `backend/app/services/agents/sql_agent.py` (to be created)

**Uses Function Calling** to generate SQL:

```python
# System message with schema context
system_message = f"""
You are a SQL generation agent for a procurement database.

Database Schema:
{schema_description}

Available Tables:
- suppliers (supplier_id, company_name, ...)
- products (product_id, product_name, list_price, ...)
- purchase_orders (po_id, supplier_id, total_amount, ...)
- ...

Rules:
1. Always use parameterized queries
2. Include proper JOINs
3. Use appropriate aggregations
4. Handle NULL values
5. Optimize for performance
"""

# Function calling for SQL generation
functions = [{
    "type": "function",
    "function": {
        "name": "generate_sql",
        "description": "Generate SQL query from intent",
        "parameters": {
            "type": "object",
            "properties": {
                "sql": {
                    "type": "string",
                    "description": "Valid SQL SELECT query"
                },
                "parameters": {
                    "type": "object",
                    "description": "Query parameters"
                },
                "explanation": {
                    "type": "string",
                    "description": "Explanation of the query"
                }
            },
            "required": ["sql", "parameters"]
        }
    }
}]

response = await llm_service.chat(
    messages=[{
        "role": "system",
        "content": system_message
    }, {
        "role": "user",
        "content": f"Generate SQL for: {intent_data}"
    }],
    tools=functions,
    tool_choice="required"
)

# Extract SQL from function call
sql_result = response.choices[0].message.tool_calls[0].function.arguments
sql_data = json.loads(sql_result)
sql_query = sql_data["sql"]
sql_params = sql_data["parameters"]
```

**Output**: SQL query + parameters

### Phase 5: SQL Execution
**Status**: ✅ IMPLEMENTED - Executed by LangChain SQL Agent or OpenAIQueryProcessor

**Note**: Calculations are performed in PostgreSQL (not by LLM) for accuracy. The SQL agent generates SQL that performs aggregations, calculations, and filtering directly in the database.

**Routes to appropriate calculation engine**:

```python
class CalculationAgent:
    def __init__(self, db_pool, python_engine):
        self.db_pool = db_pool
        self.python_engine = python_engine
    
    async def execute(self, sql_query, sql_params, query_type, intent):
        if query_type == "math":
            # Simple aggregations → SQL
            return await self._execute_sql(sql_query, sql_params)
        
        elif query_type == "forecast":
            # Complex forecasting → Python
            return await self._execute_forecast(intent)
        
        elif query_type == "filter":
            # Filtering → SQL
            return await self._execute_sql(sql_query, sql_params)
        
        else:
            # General → SQL
            return await self._execute_sql(sql_query, sql_params)
    
    async def _execute_sql(self, sql, params):
        async with self.db_pool.acquire() as conn:
            results = await conn.fetch(sql, *params.values())
            return [dict(row) for row in results]
    
    async def _execute_forecast(self, intent):
        # Use Python forecasting libraries
        # Prophet, ARIMA, etc.
        data = await self._get_time_series_data(intent)
        forecast = self.python_engine.forecast(data, method="prophet")
        return forecast
```

**Output**: Calculation results (SQL rows or Python objects)

### Phase 6: Response Formatting Agent
**Agent**: FormattingAgent
**File**: `backend/app/services/agents/formatting_agent.py`

**Status**: ✅ IMPLEMENTED - Uses gpt-4o-mini for cost optimization

```python
formatting_prompt = f"""
Format this data into a natural language response:

Query: "{query}"
Results: {json.dumps(results, indent=2)}

Requirements:
- Use markdown formatting
- Include relevant numbers
- Be concise but informative
- Highlight key insights
- Format tables nicely
"""

formatted_response = await llm_service.chat([{
    "role": "system",
    "content": "You are a response formatting agent for procurement data."
}, {
    "role": "user",
    "content": formatting_prompt
}])
```

**Output**: Formatted natural language response

---

## Complete Agentic Flow Diagram (IMPLEMENTED)

```
┌─────────────────────────────────────────────────────────────────┐
│                    USER QUERY                                     │
│  "What is the total spend?"                                     │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  chat.py → OptimizedAgentOrchestrator (if LangChain available)  │
│           OR OpenAIQueryProcessor (fallback)                    │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  [1] INPUT VALIDATOR AGENT (✅ IMPLEMENTED)                     │
│  • Validates query format (deterministic, no LLM)              │
│  • Sanitizes input                                              │
│  • Limits length to 1000 chars                                  │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  [2] CACHE CHECK (✅ IMPLEMENTED)                                │
│  • Semantic cache lookup using embeddings                      │
│  • Returns cached response if similarity > threshold            │
│  • Skips LLM calls if cache hit                                 │
└───────────────────────────┬─────────────────────────────────────┘
                            │ (cache miss)
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  [3] QUERY CLASSIFICATION AGENT (✅ IMPLEMENTED)                │
│  • Uses gpt-4o-mini (cost-optimized)                          │
│  • Classifies: spend_analysis|supplier_performance|etc.        │
│  • Runs in parallel with intent extraction                      │
│  • Returns: "filter"                                           │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  [3] INTENT EXTRACTION AGENT (LLM)                             │
│  • Extracts entities: ["product"]                               │
│  • Extracts filters: {{"price": ">100"}}                        │
│  • Extracts aggregations: []                                   │
│  • Returns: Structured intent JSON                            │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  [4] SQL GENERATION AGENT (LLM + Function Calling)              │
│  • Receives intent + schema context                            │
│  • Generates SQL: SELECT * FROM products WHERE list_price > 100│
│  • Validates SQL syntax                                         │
│  • Returns: SQL + parameters                                    │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  [5] CALCULATION ENGINE AGENT                                   │
│  • Routes to SQL engine (for filters/aggregations)             │
│  • Routes to Python engine (for forecasting)                    │
│  • Executes: asyncpg → PostgreSQL                              │
│  • Returns: Results (list of dicts)                            │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  [6] RESPONSE FORMATTING AGENT (LLM)                            │
│  • Formats results into natural language                       │
│  • Adds markdown formatting                                     │
│  • Highlights key insights                                      │
│  • Returns: Formatted response string                          │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FORMATTED RESPONSE                            │
│  "**Products with price greater than $100:**\n\n1. ..."        │
└─────────────────────────────────────────────────────────────────┘
```

---

## Agent Integration Points

### 1. Cache Integration
**Location**: Between Classification and SQL Generation

```python
# After classification
if use_cache:
    cached_intent = await cache_manager.get_intent(query_embedding)
    if cached_intent:
        # Use cached intent
        intent_data = cached_intent
    else:
        # Extract intent
        intent_data = await intent_agent.extract(query)
        await cache_manager.set_intent(query_embedding, intent_data)
```

### 2. Error Recovery
**Location**: After each agent step

```python
try:
    sql_result = await sql_agent.generate(intent)
except SQLGenerationError:
    # Fallback to simpler SQL
    sql_result = await sql_agent.generate_simple(intent)
except Exception:
    # Use cached SQL if available
    sql_result = await cache_manager.get_sql(intent_hash)
```

### 3. Metrics Collection
**Location**: After each agent step

```python
# Track agent performance
MetricsCollector.record_agent_latency(
    agent="classification",
    duration=classification_time
)
MetricsCollector.record_agent_success(
    agent="sql_generation",
    success=True
)
```

### 4. Streaming Support
**Location**: During calculation execution

```python
# Stream SQL results
async for chunk in sql_streamer.stream_query(sql, params):
    yield {
        "type": "data",
        "chunk": chunk
    }
```

---

## Agent Communication Pattern

### Sequential Agents (Current)
```
Agent 1 → Agent 2 → Agent 3 → Agent 4
```

### Parallel Agents (Optimized)
```
        ┌─→ SQL Agent
Intent ─┼─→ Calculation Agent
        └─→ Formatting Agent (waits for results)
```

### Agent Orchestration
```python
class AgentOrchestrator:
    def __init__(self):
        self.classifier = ClassificationAgent()
        self.intent_extractor = IntentAgent()
        self.sql_generator = SQLAgent()
        self.calculator = CalculationAgent()
        self.formatter = FormattingAgent()
    
    async def process(self, query):
        # Step 1: Classify
        query_type = await self.classifier.classify(query)
        
        # Step 2: Extract intent
        intent = await self.intent_extractor.extract(query)
        
        # Step 3: Generate SQL (if needed)
        if query_type in ["math", "filter", "sql"]:
            sql_result = await self.sql_generator.generate(intent)
            results = await self.calculator.execute_sql(sql_result)
        elif query_type == "forecast":
            results = await self.calculator.execute_forecast(intent)
        else:
            results = await self.calculator.execute_general(intent)
        
        # Step 4: Format response
        response = await self.formatter.format(query, results)
        
        return response
```

---

## Implementation Status

### ✅ Implemented
- `query_router.py` - Basic structure
- `llm_service.py` - LLM integration with caching
- `cache_manager.py` - Semantic caching
- `error_recovery.py` - Retry logic
- `sql_streamer.py` - Streaming support

### ⚠️ Partially Implemented
- `query_router.py` - Has structure but uses keyword matching
- Classification - Simple keyword-based, not LLM-based

### ❌ Not Implemented (To Be Created)
- `backend/app/services/agents/intent_agent.py` - Intent extraction
- `backend/app/services/agents/sql_agent.py` - SQL generation with function calling
- `backend/app/services/agents/calculation_agent.py` - Calculation routing
- `backend/app/services/agents/formatting_agent.py` - Response formatting
- `backend/app/services/agents/orchestrator.py` - Agent orchestration

---

## How to Integrate Agentic Flow

### Step 1: Update chat.py to use QueryRouter
```python
# In chat.py
from app.services.query_router import QueryRouter
from app.services.llm_service import LLMService
from app.services.cache.cache_manager import CacheManager

# Initialize agents
llm_service = LLMService(api_key=settings.openai_api_key)
cache_manager = CacheManager(redis_client, cache_config)
query_router = QueryRouter(
    llm_service=llm_service,
    cache_manager=cache_manager
)

# Use in endpoint
@router.post("/query")
async def process_query(request: QueryRequest):
    result = await query_router.process_query(
        user_query=request.query,
        context=request.context,
        use_cache=True
    )
    return QueryResponse(**result)
```

### Step 2: Create Agent Classes
Create the agent files listed in "Not Implemented" section above.

### Step 3: Update QueryRouter
Replace keyword-based classification with LLM-based agents.

### Step 4: Add Function Calling
Implement SQL generation with OpenAI function calling.

---

## Benefits of Agentic Architecture

1. **Accuracy**: LLM-based classification is more accurate than keywords
2. **Flexibility**: Handles complex queries better
3. **Maintainability**: Each agent has a single responsibility
4. **Extensibility**: Easy to add new agents
5. **Observability**: Track each agent's performance
6. **Error Recovery**: Can retry individual agents

---

## Example: Full Agentic Flow

### Query: "What's the forecasted spend for Q1 2025?"

```
1. Input Validator: ✅ Valid query
2. Classification Agent: Returns "forecast"
3. Intent Extraction Agent: Returns {
     "entities": ["spend"],
     "time_range": {"start": "2025-01-01", "end": "2025-03-31"},
     "aggregations": ["sum"]
   }
4. SQL Generation Agent: Generates SQL to get historical data
5. Calculation Agent: Routes to Python forecasting engine
   - Gets historical data via SQL
   - Runs Prophet forecast
   - Returns forecasted values
6. Response Formatting Agent: Formats as:
   "Based on historical data, the forecasted spend for Q1 2025 is $X,XXX,XXX..."
```

---

## Next Steps

1. Create agent classes in `backend/app/services/agents/`
2. Update `query_router.py` to use agents
3. Integrate with `chat.py` endpoint
4. Add function calling for SQL generation
5. Test with various query types
6. Monitor agent performance

---

This agentic architecture provides a robust, extensible system for handling complex procurement queries with high accuracy and maintainability.

