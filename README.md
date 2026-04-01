# Async Content Summarizer

Accepts a URL or raw text, processes it asynchronously via a Celery worker, and returns an AI-generated summary. Identical content is served instantly from a Redis cache on repeat submissions.

## Architecture

```
Client → FastAPI (POST /submit) → PostgreSQL (job record) → Celery Queue (Redis)
                                                                    ↓
Client ← GET /result/:id ← PostgreSQL ← Celery Worker → LLM (OpenAI / Ollama)
                                                       → Redis Cache (SHA-256 keyed)
```

| Layer | Technology |
|---|---|
| API | FastAPI + Gunicorn/Uvicorn |
| Queue / Cache | Redis 7 |
| Worker | Celery 5 |
| Database | PostgreSQL 16 + SQLAlchemy 2 async |
| LLM | OpenAI API or Ollama (local) |

## Quick Start (Docker)

```bash
cp .env.example .env
# Edit .env — set OPENAI_API_KEY (or switch LLM_PROVIDER=ollama)
docker compose up --build
```

API is available at `http://localhost:8000`. Docs at `http://localhost:8000/docs`.

## Quick Start (Local)

**Requirements:** Python 3.11+, PostgreSQL running on 5432, Redis running on 6379.

```bash
cp .env.example .env
# Edit .env — set DATABASE_URL, SYNC_DATABASE_URL, REDIS_URL to point at your local instances

pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload &
celery -A app.celery_app.celery_app worker --loglevel=info
```

## Environment Variables

See `.env.example` for all variables. Key ones:

| Variable | Description |
|---|---|
| `DATABASE_URL` | Async PostgreSQL URL (`postgresql+asyncpg://...`) |
| `SYNC_DATABASE_URL` | Sync PostgreSQL URL for Alembic (`postgresql+psycopg2://...`) |
| `REDIS_URL` | Redis URL for app cache (DB 0) |
| `CELERY_BROKER_URL` | Redis URL for Celery broker (DB 1) |
| `LLM_PROVIDER` | `openai` or `ollama` |
| `OPENAI_API_KEY` | Required when `LLM_PROVIDER=openai` |
| `OLLAMA_BASE_URL` | Required when `LLM_PROVIDER=ollama` (e.g. `http://localhost:11434/v1`) |
| `OLLAMA_MODEL` | Ollama model name (default: `llama3.2`) |

## API

### Submit content

```
POST /submit
Content-Type: application/json

{ "url": "https://example.com/article" }
// OR
{ "text": "Long content to summarize..." }
```

Response `202`:
```json
{ "job_id": "550e8400-e29b-41d4-a716-446655440000", "status": "queued" }
```

If the same content was submitted before, returns `status: "completed"` immediately (cache hit).

### Check status

```
GET /status/{job_id}
```

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "created_at": "2026-04-01T10:00:00Z",
  "updated_at": "2026-04-01T10:00:03Z"
}
```

`status` values: `queued` → `processing` → `completed` | `failed`

### Get result

```
GET /result/{job_id}
```

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "original_url": "https://example.com/article",
  "summary": "This article discusses...",
  "cached": false,
  "processing_time_ms": 2340,
  "created_at": "2026-04-01T10:00:00Z",
  "completed_at": "2026-04-01T10:00:03Z"
}
```

## Error Handling & Resilience

There are **several layers of safety nets** to catch problems before they reach the user:
- **Stateful Failures**: If an external service is down or there’s a configuration error—like a missing API key—the system catches that specifically, logs exactly what happened, and marks that job as `failed` so it doesn't get stuck in a loop.
- **Smart Deduplication**: I've implemented a **60-second consistency check** in the API. If a request fails, the system "remembers" that failure for 1 minute. This prevents spawning a flood of new, broken tasks for the same content, which keeps the system clean and saves on computing costs.
- **Resource Safety**: All database interactions are wrapped in asynchronous transactions. If any part of the background process breaks, the database simply resets that transaction, ensuring no corrupted data or "zombie" jobs are left behind.

## Observability

- **Prometheus metrics** — `GET /metrics`
- **Health check** — `GET /health` (checks PostgreSQL + Redis)
- **Celery Flower** (optional UI) — `docker compose --profile monitoring up`
