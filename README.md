# Async Content Processing Framework

A **production-ready, extensible async framework** for processing content with pluggable components. Build summarization, translation, extraction, classification, and custom NLP pipelines with ease.

**Features:** <br>
✧  **Pluggable processors** - Chain processors to build custom pipelines <br>
✧  **Async-first** - Built on FastAPI, Celery, and SQLAlchemy async <br>
✧  **Background job processing** - Queue-based async workers with Celery + Redis; submit jobs instantly, get results asynchronously <br>
✧  **4 production-ready use cases** - Summarization, Translation, Extraction, Classification <br>
✧  **Redis caching** - Intelligent deduplication and caching <br>
✧  **Multiple LLMs** - OpenAI API or Ollama (local) <br>
✧  **Flexible schema** - SQLAlchemy ORM with migrations <br>
✧  **Docker-ready** - docker-compose for zero-config setup <br>

## Architecture

### High-Level Parallel Execution

```mermaid
flowchart LR
    A[Clients] --> B[Load Balancer]

    B --> C1[API Instance 1]
    B --> C2[API Instance 2]
    B --> C3[API Instance N]

    C1 --> Q[Distributed Queue<br/>Redis / RabbitMQ]
    C2 --> Q
    C3 --> Q

    Q --> W1[Worker 1]
    Q --> W2[Worker 2]
    Q --> W3[Worker 3]
    Q --> WN[Worker N]

    W1 --> LLM[LLM<br/>OpenAI / Ollama]
    W2 --> LLM
    W3 --> LLM
    WN --> LLM

    LLM --> DB[(PostgreSQL)]

    DB --> C1
    DB --> C2
    DB --> C3
```

### Async Execution Sequence

```mermaid
sequenceDiagram
    participant U as Client
    participant API as FastAPI
    participant DB as PostgreSQL
    participant Q as Redis Queue
    participant W as Celery Worker
    participant L as LLM
    participant C as Redis Cache

    U->>API: POST /submit (url/text)

    API->>DB: Create job (status=queued)
    API->>Q: Enqueue job
    API-->>U: Return job_id

    W->>Q: Pull job
    W->>DB: Update status=processing

    W->>C: Check cache (hash)
    alt Cache Hit
        C-->>W: Cached result
    else Cache Miss
        W->>L: Process (summarize / translate / etc.)
        L-->>W: Result
        W->>C: Store cache
    end

    W->>DB: Store result (status=completed)

    U->>API: GET /result/{job_id}
    API->>DB: Fetch result
    API-->>U: Return response
```

### System Components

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
| Framework | Pluggable pipeline architecture |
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

---

# Use Cases

## 1. Content Summarization

**Summarize articles, blog posts, research papers, or any long-form content.**

### API Example

```bash
# Submit URL for summarization
curl -X POST http://localhost:8000/submit \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/article"}'

# Response (202):
# {"job_id": "550e8400-e29b-41d4-a716-446655440000", "status": "queued"}

# Check status
curl http://localhost:8000/status/550e8400-e29b-41d4-a716-446655440000

# Get result
curl http://localhost:8000/result/550e8400-e29b-41d4-a716-446655440000
```

### Python SDK Example

```python
import asyncio
from app.use_cases import SummarizationUseCase
from app.redis_client import create_redis_pool

async def summarize_article():
    redis = create_redis_pool()
    use_case = SummarizationUseCase(redis)
    
    result = await use_case.execute(
        url="https://techcrunch.com/article",
        use_cache=True
    )
    
    print(f"Summary: {result['summary']}")
    print(f"Cached: {result['cached']}")
    
    await redis.close()

asyncio.run(summarize_article())
```

**Features:**
- Automatic duplicate detection via content hashing
- Redis caching for instant repeat requests
- Supports HTML articles and raw text
- Configurable summary length

---

## 2. Content Translation

**Translate content to 100+ languages while preserving tone and meaning.**

### API Example (using framework)

```python
import asyncio
from app.use_cases import TranslationUseCase
from app.redis_client import create_redis_pool

async def translate_content():
    redis = create_redis_pool()
    use_case = TranslationUseCase(redis)
    
    result = await use_case.execute(
        url="https://example.com/article",
        target_language="Spanish",
        use_cache=True
    )
    
    print(f"Translation: {result['translation']}")
    print(f"Target Language: {result['target_language']}")
    
    await redis.close()

asyncio.run(translate_content())
```

**Supported Languages:**
- Spanish, French, German, Italian, Portuguese
- Chinese (Simplified & Traditional), Japanese, Korean
- Arabic, Hindi, Russian, Polish, Dutch
- ...and 80+ more

**Features:**
- Per-language caching
- Preserve original formatting
- Cultural and contextual awareness
- Configurable tone (formal, informal, neutral)

---

## 3. Information Extraction

**Extract structured data: entities, dates, contacts, relationships, etc.**

### API Example

```python
import asyncio
from app.use_cases import ExtractionUseCase
from app.redis_client import create_redis_pool

async def extract_entities():
    redis = create_redis_pool()
    use_case = ExtractionUseCase(redis)
    
    # Extract named entities
    result = await use_case.execute(
        text="Apple Inc. was founded by Steve Jobs in Cupertino, CA.",
        extraction_type="entities"
    )
    
    print(result['extracted_data'])
    # Output: "Organizations: Apple Inc., Cupertino Inc."
    #         "People: Steve Jobs"
    #         "Locations: Cupertino, CA"

asyncio.run(extract_entities())
```

### Extraction Types

| Type | Use Case |
|---|---|
| `entities` | Named entities (people, organizations, locations) |
| `dates` | All temporal references and time periods |
| `contacts` | Emails, phone numbers, addresses, websites |
| `relationships` | Connections between entities |
| `custom` | Define custom extraction rules |

**Examples:**
- Extract all mentions and contacts from press releases
- Pull structured data from unstructured reports
- Build knowledge graphs from documents
- Automated business intelligence gathering

---

## 4. Content Classification

**Classify content into custom categories with confidence scoring.**

### API Example

```python
import asyncio
from app.use_cases import ClassificationUseCase
from app.redis_client import create_redis_pool

async def classify_content():
    redis = create_redis_pool()
    use_case = ClassificationUseCase(redis)
    
    categories = ["tech_news", "opinion", "tutorial", "product_review"]
    
    result = await use_case.execute(
        url="https://example.com/article",
        categories=categories,
        use_cache=True
    )
    
    print(result['classification'])
    # Output: "Category: tech_news, Confidence: 95%"

asyncio.run(classify_content())
```

### Default Categories

If no categories provided, uses:
- `article`, `tutorial`, `news`, `blog`, `research`, `opinion`, `advertisement`

**Use Cases:**
- Content moderation and filtering
- Automated content routing
- Spam/phishing detection
- Quality scoring for content

---

# Framework Architecture

## Pluggable Processor Pattern

The framework is built on a processor pipeline architecture. Each processor is a reusable component:

```python
# app/framework/base.py
class PipelineProcessor(ABC):
    async def validate(context) → bool
    async def process(context) → Result
    async def on_success(context, result) → None
    async def on_error(context, error) → None
```

### Built-in Processors

| Processor | Purpose |
|---|---|
| `FetchProcessor` | Fetch URL content or use provided text |
| `LLMProcessor` | Process content with LLM (summarize, translate, extract) |
| `CacheProcessor` | Lookup cached results |
| `CacheStoreProcessor` | Store results in cache |

### Build Custom Pipelines

```python
from app.framework.base import PipelineProcessor, ProcessingPipeline, ProcessorConfig

# Create a custom processor
class CustomProcessor(PipelineProcessor):
    async def process(self, context):
        input_data = context.input_data
        # Custom logic here
        return processed_result

# Chain processors
pipeline = ProcessingPipeline("my_pipeline")
pipeline.add_processor(FetchProcessor(config))
pipeline.add_processor(CustomProcessor(config))
pipeline.add_processor(LLMProcessor(config))

# Execute
context = await pipeline.execute(input_data)
summary = context.get_result("llm_processor")
```

---

## Building a Custom Use Case

Create a reusable use case by combining processors:

```python
# app/use_cases/my_use_case.py
from app.framework.base import ProcessingPipeline, ProcessorConfig
from app.processors import *

class MyUseCase:
    def __init__(self, redis_client=None):
        self.redis_client = redis_client

    async def execute(self, url=None, text=None):
        input_data = {"url": url, "text": text}
        
        pipeline = ProcessingPipeline("my_use_case")
        pipeline.add_processor(CacheProcessor(...))
        pipeline.add_processor(FetchProcessor(...))
        pipeline.add_processor(LLMProcessor(...))
        pipeline.add_processor(CacheStoreProcessor(...))
        
        context = await pipeline.execute(input_data)
        
        if context.errors:
            raise Exception(f"Failed: {context.errors[0]}")
        
        return {
            "result": context.get_result("key"),
            "cached": context.get_result("cache_lookup") is not None
        }
```

---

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
  "status": "completed",
  "summary": "This is the AI-generated summary...",
  "processing_time_ms": 2843,
  "cached": false
}
```

### Health check

```
GET /health
```

```json
{ "status": "ok" }
```

---

## Project Structure

```
app/
├── framework/              # Core pipeline framework
│   ├── __init__.py
│   └── base.py            # PipelineProcessor, ProcessingPipeline, ProcessingContext
├── use_cases/             # Reusable use cases (plug-and-play)
│   ├── __init__.py
│   ├── summarization_uc.py
│   ├── translation_uc.py
│   ├── extraction_uc.py
│   └── classification_uc.py
├── processors.py          # Built-in processor components
├── main.py               # FastAPI app factory
├── routes.py             # API endpoints
├── models.py             # SQLAlchemy ORM models
├── schemas.py            # Pydantic request/response schemas
├── config.py             # Settings and environment variables
├── database.py           # Database setup
├── llm.py                # LLM integration (OpenAI/Ollama)
├── fetcher.py            # URL content fetching
├── cache.py              # Caching utilities
├── worker.py             # Celery async worker
├── celery_app.py         # Celery configuration
├── redis_client.py       # Redis connection pool
└── exceptions.py         # Custom exceptions
```

---

## Extending the Framework

### Create a New Use Case

```python
# app/use_cases/sentiment_analysis_uc.py
from app.framework.base import ProcessingPipeline, ProcessorConfig
from app.processors import FetchProcessor, LLMProcessor

class SentimentAnalysisUseCase:
    async def execute(self, url=None, text=None):
        pipeline = ProcessingPipeline("sentiment_analysis")
        
        pipeline.add_processor(FetchProcessor(...))
        
        # Custom sentiment processor
        class SentimentProcessor(LLMProcessor):
            async def process(self, context):
                content = context.results.get("fetch")
                system_prompt = "Analyze sentiment: positive, negative, or neutral. Response format: SENTIMENT: [score 0-100]"
                return await generate_summary(content, system_prompt)
        
        pipeline.add_processor(SentimentProcessor(...))
        context = await pipeline.execute({"url": url, "text": text})
        return context.get_result("sentiment_processor")
```

### Create a Custom Processor

```python
# app/processors.py (add method or new file)
from app.framework.base import PipelineProcessor, ProcessorConfig

class CustomProcessor(PipelineProcessor):
    async def validate(self, context):
        # Optional: validate input
        return True
    
    async def process(self, context):
        # Your processing logic
        input_data = context.input_data
        result = await your_async_function(input_data)
        return result
    
    async def on_success(self, context, result):
        logger.info(f"Success: {result}")
    
    async def on_error(self, context, error):
        logger.error(f"Error: {error}")
```

---

## Monitoring & Logging

### Structured Logging

All components use `structlog` for JSON-structured logging:

```
{"event": "job_queued", "job_id": "550e8400...", "timestamp": "2026-04-01T10:00:00Z"}
{"event": "cache_hit", "content_hash": "sha256...", "timestamp": "2026-04-01T10:00:01Z"}
{"event": "llm_summary_generated", "tokens": 145, "model": "gpt-4o-mini"}
```

### Metrics & Observability

- **Prometheus metrics** exposed at `/metrics`
- **Request latency** tracked in `X-Process-Time-Ms` header
- **Database/Redis performance** tracked in logs

---

## Performance Tips

1. **Enable Redis caching** - Identical content returns instantly
2. **Batch requests** - Use Celery for background processing
3. **Configure concurrency** - Set `CELERY_WORKER_CONCURRENCY` for your hardware
4. **Use Ollama locally** - Avoid OpenAI API latency for development
5. **Monitor queue depth** - Scale workers on high load

---

## Development

### Running Tests

```bash
pytest app/ -v
```

### Database Migrations

```bash
# Create a migration
alembic revision --autogenerate -m "Add new column"

# Apply migrations
alembic upgrade head

# Downgrade
alembic downgrade -1
```

### Local LLM (Ollama)

```bash
# Install Ollama: https://ollama.ai
ollama pull llama3.2
ollama serve

# In .env:
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434/v1
```

---

## License

MIT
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
