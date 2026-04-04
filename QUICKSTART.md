# Quick Start Guide - Async Processing Framework

## 5-Minute Setup

### 1. Docker (Recommended)

```bash
cd /path/to/Summarisation
cp .env.example .env
# Edit .env and set OPENAI_API_KEY
docker compose up --build
```

**API will be at**: `http://localhost:8000`  
**API Docs**: `http://localhost:8000/docs`

### 2. Local Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Setup database
alembic upgrade head

# Start API (Terminal 1)
uvicorn app.main:app --reload

# Start Celery worker (Terminal 2)
celery -A app.celery_app.celery_app worker --loglevel=info
```

---

## Common Tasks

### Task 1: Summarize a URL

**Using API:**
```bash
curl -X POST http://localhost:8000/submit \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/article"}'
```

**Using Python:**
```python
import asyncio
from app.use_cases import SummarizationUseCase
from app.redis_client import create_redis_pool

async def main():
    redis = create_redis_pool()
    use_case = SummarizationUseCase(redis)
    result = await use_case.execute(url="https://example.com/article")
    print(result['summary'])
    await redis.close()

asyncio.run(main())
```

---

### Task 2: Translate Content

```python
import asyncio
from app.use_cases import TranslationUseCase
from app.redis_client import create_redis_pool

async def main():
    redis = create_redis_pool()
    use_case = TranslationUseCase(redis)
    
    result = await use_case.execute(
        text="Hello World",
        target_language="Spanish"
    )
    print(result['translation'])  # "Hola Mundo"

asyncio.run(main())
```

---

### Task 3: Extract Entities

```python
import asyncio
from app.use_cases import ExtractionUseCase
from app.redis_client import create_redis_pool

async def main():
    redis = create_redis_pool()
    use_case = ExtractionUseCase(redis)
    
    result = await use_case.execute(
        text="John Smith works at Google in California",
        extraction_type="entities"
    )
    print(result['extracted_data'])

asyncio.run(main())
```

---

### Task 4: Classify Content

```python
import asyncio
from app.use_cases import ClassificationUseCase
from app.redis_client import create_redis_pool

async def main():
    redis = create_redis_pool()
    use_case = ClassificationUseCase(redis)
    
    result = await use_case.execute(
        text="Step-by-step guide on building APIs with FastAPI",
        categories=["tutorial", "article", "blog", "news"]
    )
    print(result['classification'])

asyncio.run(main())
```

---

### Task 5: Build Custom Pipeline

```python
import asyncio
from app.framework.base import (
    PipelineProcessor, 
    ProcessingPipeline,
    ProcessorConfig,
    ProcessingContext
)
from app.processors import FetchProcessor, LLMProcessor

class MetaDescriptionProcessor(PipelineProcessor):
    """Extract meta description from content."""
    async def process(self, context: ProcessingContext):
        content = context.results.get("fetch")
        from app.llm import generate_summary
        prompt = "Extract a 2-sentence meta description for this content."
        return await generate_summary(content, system_prompt=prompt)

async def main():
    pipeline = ProcessingPipeline("meta_extraction")
    
    pipeline.add_processor(FetchProcessor(
        ProcessorConfig(name="fetch")
    ))
    pipeline.add_processor(MetaDescriptionProcessor(
        ProcessorConfig(name="meta_desc")
    ))
    
    input_data = {"url": "https://example.com/article"}
    context = await pipeline.execute(input_data)
    
    print(context.get_result("meta_desc"))

asyncio.run(main())
```

---

## Check API Status

```bash
# Health check
curl http://localhost:8000/health

# Framework info
curl http://localhost:8000/api/v1/info

# Get job status
curl http://localhost:8000/status/{job_id}

# Get result
curl http://localhost:8000/result/{job_id}
```

---

## Interactive API Docs

Open in browser: `http://localhost:8000/docs`

This gives you:
- ✅ Interactive endpoint testing
- ✅ Request/response examples
- ✅ Schema documentation
- ✅ Try-it-out functionality

---

## Running Examples

```bash
# All examples
python -m examples

# Or individual parts:
python -c "
import asyncio
from examples import example_summarization
asyncio.run(example_summarization())
"
```

---

## Configuration

### .env File

```shell
# LLM Provider
LLM_PROVIDER=openai  # or 'ollama'
OPENAI_API_KEY=sk-...

# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost/dbname
SYNC_DATABASE_URL=postgresql+psycopg2://user:pass@localhost/dbname

# Redis
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/1

# Cache
CACHE_TTL_SECONDS=86400

# LLM Settings
OPENAI_MODEL=gpt-4o-mini
OPENAI_MAX_TOKENS=1024
LLM_REQUEST_TIMEOUT_SECONDS=60

# Fetcher Settings
FETCHER_TIMEOUT_SECONDS=15
MAX_TEXT_INPUT_CHARS=50000
```

---

## Monitoring

### Logs

All components log structured JSON:
```
{"event": "job_completed", "job_id": "...", "elapsed_ms": 2500}
{"event": "cache_hit", "content_hash": "sha256..."}
{"event": "llm_error", "model": "gpt-4o-mini", "reason": "rate_limit"}
```

View with:
```bash
# Docker logs
docker compose logs -f

# Celery worker logs
celery -A app.celery_app.celery_app worker --loglevel=debug
```

### Metrics

Prometheus metrics at: `http://localhost:8000/metrics`

---

## Troubleshooting

### Redis Connection Failed
```bash
# Check Redis running
redis-cli ping  # Should return PONG

# Or use Docker
docker run -d -p 6379:6379 redis:7
```

### PostgreSQL Connection Failed
```bash
# Check PostgreSQL running
psql -U postgres

# Or use Docker
docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=password postgres:16
```

### Celery Worker Not Processing
```bash
# Start worker with verbose logging
celery -A app.celery_app.celery_app worker --loglevel=debug

# Check worker is connected
celery -A app.celery_app.celery_app inspect active
```

### API Returns 500 Error
```bash
# Check logs
docker compose logs -f api

# Or locally
# Look at console output where you ran uvicorn
```

---

## Development Tips

### Debug Single Function
```python
import asyncio
from app.fetcher import fetch_url_content

async def test():
    content = await fetch_url_content("https://example.com")
    print(content[:100])

asyncio.run(test())
```

### Test LLM Integration
```python
import asyncio
from app.llm import generate_summary

async def test():
    response = await generate_summary(
        "Hello world, this is a test",
        system_prompt="Echo the input back"
    )
    print(response)

asyncio.run(test())
```

### Test Cache
```python
import asyncio
from app.cache import compute_content_hash, set_cached_summary, get_cached_summary
from app.redis_client import create_redis_pool

async def test():
    redis = create_redis_pool()
    
    hash = compute_content_hash("test")
    await set_cached_summary(redis, hash, {"summary": "Test"})
    result = await get_cached_summary(redis, hash)
    print(result)
    
    await redis.close()

asyncio.run(test())
```

---

## Next Steps

1. **Read** [FRAMEWORK.md](FRAMEWORK.md) for deep dive
2. **Run** `examples.py` to see all use cases
3. **Create** custom processor or use case
4. **Deploy** to production with proper settings

---

## File Structure

```
Summarisation/
├── README.md               # Main documentation
├── FRAMEWORK.md           # Framework developer guide
├── QUICKSTART.md          # This file
├── examples.py            # Working examples
├── requirements.txt       # Python dependencies
├── docker-compose.yml     # Docker setup
├── .env.example          # Environment template
└── app/
    ├── framework/         # Core framework
    ├── use_cases/        # Reusable use cases
    ├── processors.py     # Built-in processors
    ├── main.py
    ├── routes.py
    └── ...
```

---

Happy building! For questions, see [FRAMEWORK.md](FRAMEWORK.md) or [README.md](README.md). 🚀
