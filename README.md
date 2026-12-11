# Analytra — Procurement & Sales Chatbot

Ask questions about a manufacturing ERP database in plain English. The backend turns the
question into SQL with an LLM, runs it safely against PostgreSQL, and answers in natural
language. Role-based access keeps sales and procurement data separate.

## How a question is answered

```
React (Vite) ──cookie session──▶ FastAPI  /api/chat/query
                                   │
                                   ├─ auth + permission check (query_data)
                                   ├─ Vanna (ChromaDB-trained) generates SQL
                                   │     └─ falls back to OpenAI text-to-SQL if Vanna fails
                                   ├─ sql_safety.validate_readonly_sql   (parse with sqlglot)
                                   ├─ QueryValidator                      (role → allowed tables)
                                   ├─ sql_safety.fetch_readonly           (READ ONLY txn, timeout, row cap)
                                   └─ LLM summarises the rows
```

Generated SQL must be a single read-only `SELECT` over the business tables. Writes,
DDL, data-modifying CTEs, system catalogs, `users`/`sessions`, and dangerous functions
(`pg_read_file`, `pg_sleep`, `dblink`, …) are rejected, and execution happens in a
read-only transaction so a validator miss still cannot change data.
See `backend/app/services/sql_safety.py` and `backend/tests/test_sql_safety.py`.

## Repository layout

```
backend/
  app/
    main.py                 app factory, lifespan (DB pool, Redis, services)
    api/routes/             auth, users, chat, dashboard, health, metrics
    api/middleware/         error handler, auth + permission dependencies
    core/                   settings, cache config, exceptions, metrics, logging
    services/
      text_to_sql.py        OpenAI text-to-SQL + result formatting
      vanna_processor.py    Vanna text-to-SQL (primary path)
      sql_safety.py         SQL validation + read-only execution
      query_validator.py    role-based table access
      auth_service.py, user_service.py, rbac_service.py
      cache/semantic_cache.py   Redis vector cache for generated SQL
      metrics_calculator.py, scheduled_tasks.py   dashboard metrics
  database/                 schema, migrations, data generation, Vanna training
  tests/                    pytest unit tests
frontend/                   React + Vite SPA
monitoring/                 Prometheus + Grafana config
scripts/                    end-to-end question runners against a live API
docs/                       architecture notes, demo material, test reports
```

## Setup

### 1. Configure

```bash
cp .env.example backend/.env
# set OPENAI_API_KEY at minimum
```

### 2a. Run everything with Docker

```bash
docker compose up --build
```

Postgres, Redis Stack, the API (http://localhost:8000), Prometheus (:9090) and Grafana (:3000).

### 2b. Or run the backend locally

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Needs a reachable Postgres (`DATABASE_URL`) and Redis Stack (`REDIS_HOST`/`REDIS_PORT`).
Without Redis the app still works, with no session cache or semantic cache.

### 3. Database and first admin

```bash
cd backend
psql "$DATABASE_URL" -f database/schema.sql
psql "$DATABASE_URL" -f database/migrations/001_add_auth_tables.sql
psql "$DATABASE_URL" -f database/migrations/002_update_roles_for_sales_procurement.sql
python database/init_admin_user.py      # prints a generated password unless DEFAULT_ADMIN_PASSWORD is set
python database/train_vanna.py          # optional: train Vanna on the schema
```

### 4. Frontend

```bash
cd frontend
npm install
npm run dev        # http://localhost:3001, proxies /api to :8000
```

For a production build served from another origin, set `VITE_API_BASE_URL` at build time
and add that origin to `CORS_ORIGINS`.

## Tests

```bash
cd backend && pytest
```

`scripts/test_demo_questions.py` and `scripts/test_chatbot_batch.py` run real questions
against a running API (they need valid user credentials).

## API

| Method | Path | Notes |
|---|---|---|
| POST | `/api/auth/login`, `/api/auth/logout` | cookie session |
| GET | `/api/auth/me`, `/api/auth/permissions` | |
| POST | `/api/chat/query` | needs `query_data` |
| POST | `/api/chat/validate` | generate SQL without running it |
| GET | `/api/dashboard/metrics`, `/spend-details`, `/sales-details`, `/savings-details` | needs `view_dashboard`, filtered by role |
| GET/POST/PUT/DELETE | `/api/users…` | user management permissions |
| GET | `/api/health`, `/api/health/liveness`, `/api/health/readiness` | |
| GET | `/api/metrics` | Prometheus |

## Before production

- Set `COOKIE_SECURE=true`, a real `CORS_ORIGINS`, and non-default Postgres and Grafana passwords.
- Give the app a Postgres role that can only `SELECT` from the business tables, for a third
  layer of protection under the validator and read-only transactions.
- Add rate limiting on `/api/auth/login` and `/api/chat/query`.
