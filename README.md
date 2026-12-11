# Procurement Chatbot - Enhanced Architecture

A production-ready AI-powered chatbot for procurement data queries with comprehensive caching, error handling, observability, and streaming capabilities.

## Features

### 1. Semantic Caching (Critical)
- **Redis-based semantic cache** using vector similarity search
- Caches LLM responses based on semantic similarity (not exact matches)
- Configurable TTL per query type
- Cache statistics and hit rate tracking

### 2. Error Handling Taxonomy
- Comprehensive error exception hierarchy
- User-friendly error messages
- Global error handler middleware
- Error recovery strategies with retry logic and fallbacks
- Circuit breaker pattern for external services

### 3. Observability & Monitoring
- **Prometheus metrics** for:
  - Query performance (latency, throughput)
  - Calculation accuracy validation
  - System health (DB connections, memory, CPU)
  - LLM usage and costs
  - Cache performance
- **Structured JSON logging** with correlation IDs
- **Health check endpoints** for all components
- **Grafana dashboards** for visualization

### 4. Streaming Support
- **SQL query streaming** with row-by-row async generators
- **WebSocket endpoints** for real-time streaming
- **Frontend integration** with progress indicators
- Backpressure handling for large result sets

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend Layer                            │
│  React/Next.js SPA with WebSocket streaming                 │
└───────────────────────┬─────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────────┐
│                  API Gateway Layer                           │
│  FastAPI with error handling, metrics, health checks        │
└───────────────────────┬─────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────────┐
│              AI/LLM Processing Layer                         │
│  Query Router → LLM Service (with semantic cache)          │
└───────────────────────┬─────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────────┐
│          Calculation Engine                                 │
│  SQL Calculator | Python Math Engine | Formula Parser        │
└───────────────────────┬─────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────────┐
│              Data Access Layer                               │
│  mCP Postgres Server | Redis Cache | Vector DB             │
└───────────────────────┬─────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────────┐
│              Database Layer                                   │
│  PostgreSQL (multiple instances)                            │
└──────────────────────────────────────────────────────────────┘
```

## Project Structure

```
ajan_proj/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── routes/
│   │   │   │   ├── health.py          # Health check endpoints
│   │   │   │   ├── streaming.py       # WebSocket streaming
│   │   │   │   └── metrics.py         # Prometheus metrics
│   │   │   ├── middleware/
│   │   │   │   └── error_handler.py  # Global error handling
│   │   │   └── websocket/
│   │   │       └── stream_handler.py  # WebSocket management
│   │   ├── core/
│   │   │   ├── config.py              # Application config
│   │   │   ├── cache_config.py        # Cache configuration
│   │   │   ├── exceptions.py          # Error taxonomy
│   │   │   ├── metrics.py             # Prometheus metrics
│   │   │   └── logging_config.py      # Structured logging
│   │   ├── services/
│   │   │   ├── cache/
│   │   │   │   ├── semantic_cache.py  # Semantic caching
│   │   │   │   └── cache_manager.py   # Cache management
│   │   │   ├── streaming/
│   │   │   │   └── sql_streamer.py    # SQL streaming
│   │   │   ├── llm_service.py         # LLM with caching
│   │   │   ├── query_router.py        # Query processing
│   │   │   └── error_recovery.py      # Error recovery
│   │   └── utils/
│   │       └── logger.py              # Logging utilities
│   ├── requirements.txt
│   └── main.py
│
├── frontend/
│   └── src/
│       ├── services/
│       │   └── streaming_api.ts        # WebSocket client
│       └── components/
│           └── Chat/
│               └── StreamingMessage.tsx
│
└── monitoring/
    ├── docker-compose.monitoring.yml
    ├── prometheus/
    │   ├── prometheus.yml
    │   └── alerts.yml
    └── grafana/
        └── provisioning/
```

## Setup

### 1. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Environment Configuration

Create a `.env` file in the backend directory:

```env
# LLM
OPENAI_API_KEY=your_key_here
LLM_MODEL=gpt-4

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/procurement_db

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379

# Cache
SEMANTIC_SIMILARITY_THRESHOLD=0.85
CACHE_DEFAULT_TTL=3600
```

### 3. Start Backend

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Start Monitoring (Optional)

```bash
cd monitoring
docker-compose -f docker-compose.monitoring.yml up -d
```

Access:
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (admin/admin)

## API Endpoints

### Health Checks
- `GET /api/health` - Full health check
- `GET /api/health/liveness` - Liveness probe
- `GET /api/health/readiness` - Readiness probe

### Metrics
- `GET /api/metrics` - Prometheus metrics

### Streaming
- `WS /api/stream/ws` - WebSocket streaming endpoint

## Key Components

### Semantic Cache
- Uses Redis with RediSearch for vector similarity
- Cosine similarity threshold: 0.85 (configurable)
- TTL varies by query type (math: 30min, general: 2hr)

### Error Handling
- Comprehensive exception hierarchy
- Automatic retry with exponential backoff
- Circuit breaker for external services
- Graceful degradation with cached fallbacks

### Metrics
- Query latency (p50, p95, p99)
- Cache hit/miss rates
- LLM token usage and costs
- System resource usage
- Calculation accuracy metrics

### Streaming
- Row-by-row SQL result streaming
- WebSocket-based real-time updates
- Progress indicators for long operations
- Backpressure handling

## Development

### Running Tests
```bash
pytest backend/tests/
```

### Code Quality
```bash
black backend/
flake8 backend/
mypy backend/
```

## Production Considerations

1. **Security**: Configure CORS, authentication, and rate limiting
2. **Scaling**: Use connection pooling, horizontal scaling
3. **Monitoring**: Set up alerting rules in Prometheus
4. **Caching**: Tune cache TTLs based on data freshness requirements
5. **Error Handling**: Configure error notification systems

## License

[Your License Here]

