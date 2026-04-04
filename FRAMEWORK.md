# Async Processing Framework - Developer Guide

## Table of Contents

1. [Overview](#overview)
2. [Core Concepts](#core-concepts)
3. [Built-in Processors](#built-in-processors)
4. [Creating Custom Processors](#creating-custom-processors)
5. [Building Use Cases](#building-use-cases)
6. [API Integration](#api-integration)
7. [Best Practices](#best-practices)
8. [Troubleshooting](#troubleshooting)

---

## Overview

The Async Processing Framework is a pluggable, composable pipeline architecture for building asynchronous content processing workflows. It's designed to be:

- **Modular** - Each processor is independent and reusable
- **Extensible** - Easy to add custom processors and use cases
- **Async-first** - Built on top of FastAPI, Celery, and async/await
- **Cacheable** - Intelligent caching with content-based deduplication
- **Observable** - Structured logging and error handling

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    ProcessingPipeline                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │  Processor1  │→ │  Processor2  │→ │  Processor3  │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
│                                                              │
│  Each processor receives ProcessingContext                  │
│  and returns a result that flows to the next step          │
└─────────────────────────────────────────────────────────────┘

ProcessingContext:
├── input_data: Any          # Original input
├── metadata: dict           # Context metadata
├── results: dict            # Processor results by name
└── errors: list[str]        # Accumulated errors
```

---

## Core Concepts

### PipelineProcessor

Base class for all processors:

```python
from app.framework.base import PipelineProcessor, ProcessingContext, ProcessorConfig

class MyProcessor(PipelineProcessor):
    """Custom processor template."""
    
    async def validate(self, context: ProcessingContext) -> bool:
        """Validate input before processing. Optional."""
        return True
    
    async def process(self, context: ProcessingContext) -> str:
        """Main processing logic. Must be implemented."""
        data = context.input_data
        # Process here
        return result
    
    async def on_success(self, context: ProcessingContext, result: str) -> None:
        """Called after successful processing. Optional."""
        logger.info(f"Success: {result}")
    
    async def on_error(self, context: ProcessingContext, error: Exception) -> None:
        """Called on error. Optional."""
        logger.error(f"Error: {error}")
```

### ProcessingContext

Flows through the pipeline, collecting results:

```python
context = ProcessingContext(
    input_data={"url": "https://example.com"},
    metadata={"user_id": "123"}
)

# Processors add results
context.set_result("fetch", "fetched content")

# And retrieve previous results
content = context.get_result("fetch")

# Track errors
context.add_error("Something went wrong")
```

### ProcessingPipeline

Chains processors together:

```python
pipeline = ProcessingPipeline("my_pipeline")
pipeline.add_processor(processor1)
pipeline.add_processor(processor2)
pipeline.add_processor(processor3)

# Execute
context = await pipeline.execute(
    input_data={"url": "..."},
    metadata={"key": "value"}
)

# Check results
summary = context.get_result("processor2_name")
if context.errors:
    print(f"Errors: {context.errors}")
```

---

## Built-in Processors

### 1. CacheProcessor

Check Redis cache for existing results.

```python
from app.processors import CacheProcessor
from app.framework.base import ProcessorConfig

cache_processor = CacheProcessor(
    config=ProcessorConfig(
        name="cache_lookup",
        enabled=True,
        timeout_seconds=5
    ),
    redis_client=redis
)

pipeline.add_processor(cache_processor)
```

**Input**: `{"content_hash": "sha256hash"}`  
**Output**: `{"summary": "...", "job_id": "..."} or None`

---

### 2. FetchProcessor

Fetch URL content or use provided text.

```python
from app.processors import FetchProcessor

fetch_processor = FetchProcessor(
    config=ProcessorConfig(
        name="fetch",
        enabled=True,
        timeout_seconds=30
    )
)

pipeline.add_processor(fetch_processor)
```

**Input**: `{"url": "https://...", "text": "..."}`  
**Output**: `"fetched/cleaned content"`

---

### 3. LLMProcessor

Process content with LLM (OpenAI or Ollama).

```python
from app.processors import LLMProcessor

llm_processor = LLMProcessor(
    config=ProcessorConfig(
        name="llm_summarize",
        enabled=True,
        timeout_seconds=60
    )
)

pipeline.add_processor(llm_processor)
```

**Input**: `{"content": "...", "task": "summarize", "system_prompt": "..."}`  
**Output**: `"LLM response text"`

**Supported Tasks**: `summarize`, `translate`, `extract`, `classify`

---

### 4. CacheStoreProcessor

Store results in Redis cache.

```python
from app.processors import CacheStoreProcessor

cache_store = CacheStoreProcessor(
    config=ProcessorConfig(
        name="cache_store",
        enabled=True,
        timeout_seconds=5
    ),
    redis_client=redis,
    ttl_seconds=86400
)

pipeline.add_processor(cache_store)
```

**Input**: `{"content_hash": "sha256", "data": {...}}`  
**Output**: `True or False`

---

## Creating Custom Processors

### Example 1: Text Statistics Processor

```python
from app.framework.base import PipelineProcessor, ProcessingContext, ProcessorConfig
import logging

logger = logging.getLogger(__name__)

class TextStatsProcessor(PipelineProcessor):
    """Calculate text statistics."""
    
    async def validate(self, context: ProcessingContext) -> bool:
        """Ensure text is available."""
        text = context.get_result("fetch") or context.input_data.get("text")
        return bool(text) and len(text) > 0
    
    async def process(self, context: ProcessingContext) -> dict:
        """Calculate statistics."""
        text = context.get_result("fetch") or context.input_data.get("text")
        
        stats = {
            "word_count": len(text.split()),
            "character_count": len(text),
            "line_count": len(text.split('\n')),
            "paragraph_count": len([p for p in text.split('\n\n') if p.strip()]),
            "avg_word_length": sum(len(w) for w in text.split()) / len(text.split()),
        }
        
        logger.info(f"Text stats calculated: {stats}")
        return stats
    
    async def on_success(self, context, result):
        logger.info(f"Stats processor completed: {result['word_count']} words")
```

**Usage:**

```python
pipeline = ProcessingPipeline("text_analysis")
pipeline.add_processor(FetchProcessor(...))
pipeline.add_processor(TextStatsProcessor(ProcessorConfig(name="stats")))

context = await pipeline.execute({"url": "https://..."})
stats = context.get_result("stats")
print(f"Word count: {stats['word_count']}")
```

---

### Example 2: Sentiment Analysis Processor

```python
from app.framework.base import PipelineProcessor, ProcessingContext, ProcessorConfig
from app.llm import generate_summary

class SentimentProcessor(PipelineProcessor):
    """Analyze sentiment of content."""
    
    async def process(self, context: ProcessingContext) -> dict:
        """Analyze sentiment using LLM."""
        text = context.get_result("fetch") or context.input_data.get("text")
        
        system_prompt = (
            "Analyze the sentiment of the following text. "
            "Respond with: SENTIMENT: [positive/negative/neutral], CONFIDENCE: [0-100]%"
        )
        
        response = await generate_summary(text, system_prompt=system_prompt)
        
        # Parse response
        sentiment = "unknown"
        confidence = 0
        
        if "positive" in response.lower():
            sentiment = "positive"
        elif "negative" in response.lower():
            sentiment = "negative"
        else:
            sentiment = "neutral"
        
        # Extract confidence score
        import re
        match = re.search(r'(\d+)%', response)
        if match:
            confidence = int(match.group(1))
        
        return {"sentiment": sentiment, "confidence": confidence}
```

---

### Example 3: Rate Limiting Processor

```python
from app.framework.base import PipelineProcessor, ProcessingContext, ProcessorConfig
from datetime import datetime, timedelta
import asyncio

class RateLimitProcessor(PipelineProcessor):
    """Simple rate limiting by content hash."""
    
    def __init__(self, config, max_per_minute=10):
        super().__init__(config)
        self.max_per_minute = max_per_minute
        self.requests = {}  # content_hash -> list of timestamps
    
    async def validate(self, context: ProcessingContext) -> bool:
        """Check if rate limit exceeded."""
        content_hash = context.input_data.get("content_hash", "unknown")
        now = datetime.now()
        one_minute_ago = now - timedelta(minutes=1)
        
        # Clean old requests
        if content_hash in self.requests:
            self.requests[content_hash] = [
                ts for ts in self.requests[content_hash]
                if ts > one_minute_ago
            ]
        else:
            self.requests[content_hash] = []
        
        # Check limit
        if len(self.requests[content_hash]) >= self.max_per_minute:
            context.add_error(f"Rate limit exceeded for {content_hash}")
            return False
        
        # Record request
        self.requests[content_hash].append(now)
        return True
    
    async def process(self, context: ProcessingContext) -> bool:
        """Rate limiting passed."""
        return True
```

---

## Building Use Cases

A use case is a higher-level abstraction that builds a complete pipeline for a specific task.

### Template

```python
# app/use_cases/my_use_case.py
from app.framework.base import ProcessingPipeline, ProcessorConfig
from app.processors import *
import logging

logger = logging.getLogger(__name__)

class MyUseCase:
    """Description of what this use case does."""
    
    def __init__(self, redis_client=None):
        self.redis_client = redis_client
    
    async def execute(self, url=None, text=None, **options) -> dict:
        """
        Execute the use case.
        
        Args:
            url: URL to process
            text: Raw text to process
            **options: Additional options
        
        Returns:
            dict with results
        """
        # Validate input
        if not url and not text:
            raise ValueError("Either 'url' or 'text' must be provided")
        
        # Prepare input data
        input_data = {"url": url, "text": text}
        
        # Build pipeline
        pipeline = ProcessingPipeline("my_use_case")
        
        # Add processors in order
        if self.redis_client:
            pipeline.add_processor(CacheProcessor(...))
        
        pipeline.add_processor(FetchProcessor(...))
        pipeline.add_processor(MyCustomProcessor(...))
        
        if self.redis_client:
            pipeline.add_processor(CacheStoreProcessor(...))
        
        # Execute
        context = await pipeline.execute(input_data)
        
        # Handle errors
        if context.errors:
            logger.error(f"Use case failed: {context.errors}")
            raise Exception(f"Failed: {context.errors[0]}")
        
        # Return results
        return {
            "result": context.get_result("processor_name"),
            "cached": context.get_result("cache_lookup") is not None,
        }
```

### Example: Keyword Extraction Use Case

```python
from app.use_cases import ExtractionUseCase
from app.processors import LLMProcessor
from app.llm import generate_summary

class KeywordExtractionUseCase:
    """Extract keywords from content."""
    
    def __init__(self, redis_client=None, num_keywords=10):
        self.redis_client = redis_client
        self.num_keywords = num_keywords
    
    async def execute(self, url=None, text=None, num_keywords=None):
        """Extract top keywords."""
        if not url and not text:
            raise ValueError("Either 'url' or 'text' must be provided")
        
        num = num_keywords or self.num_keywords
        
        from app.cache import compute_content_hash
        content_hash = compute_content_hash(f"{url or text}:keywords:{num}")
        
        input_data = {
            "url": url,
            "text": text,
            "content_hash": content_hash,
            "num_keywords": num,
        }
        
        pipeline = ProcessingPipeline("keyword_extraction")
        
        # Cache lookup
        if self.redis_client:
            pipeline.add_processor(CacheProcessor(
                ProcessorConfig(name="cache_lookup", enabled=True),
                self.redis_client
            ))
        
        # Fetch
        pipeline.add_processor(FetchProcessor(
            ProcessorConfig(name="fetch", enabled=True)
        ))
        
        # Custom keyword processor
        class KeywordProcessor(PipelineProcessor):
            async def process(self, context):
                content = context.results.get("fetch")
                system_prompt = (
                    f"Extract the top {num} most important keywords from the following text. "
                    "Format as a comma-separated list."
                )
                return await generate_summary(content, system_prompt=system_prompt)
        
        pipeline.add_processor(KeywordProcessor(
            ProcessorConfig(name="keywords")
        ))
        
        # Cache store
        if self.redis_client:
            pipeline.add_processor(CacheStoreProcessor(
                ProcessorConfig(name="cache_store"),
                self.redis_client
            ))
        
        context = await pipeline.execute(input_data)
        
        if context.errors:
            raise Exception(context.errors[0])
        
        return {
            "keywords": context.get_result("keywords"),
            "num_keywords": num,
            "cached": context.get_result("cache_lookup") is not None,
        }
```

---

## API Integration

### Adding New API Endpoints

```python
# app/api_extensions.py - ALREADY EXISTS

from fastapi import APIRouter, Depends
from app.use_cases import MyUseCase
from app.redis_client import get_redis
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1", tags=["my_feature"])

class MyRequest(BaseModel):
    url: str | None = None
    text: str | None = None

class MyResponse(BaseModel):
    result: str
    data: dict

@router.post("/my-endpoint", response_model=MyResponse)
async def my_endpoint(body: MyRequest, redis = Depends(get_redis)):
    """My endpoint documentation."""
    use_case = MyUseCase(redis)
    result = await use_case.execute(url=body.url, text=body.text)
    
    return MyResponse(
        result=result["result"],
        data=result
    )
```

### Register in Main App

```python
# app/main.py
from app.api_extensions import my_router

def create_app():
    app = FastAPI(...)
    app.include_router(my_router)
    return app
```

---

## Best Practices

### 1. Error Handling

```python
try:
    context = await pipeline.execute(input_data)
    
    if context.errors:
        logger.error(f"Pipeline errors: {context.errors}")
        # Handle gracefully
    
    result = context.get_result("processor_name")
    if not result:
        logger.warning("No result returned")
        
except Exception as e:
    logger.exception("Unexpected error in pipeline")
    raise
```

### 2. Caching Strategy

```python
# Always include cache lookup before CPU-intensive work
if redis_client:
    pipeline.add_processor(CacheProcessor(...))

# And cache results after computation
if redis_client:
    pipeline.add_processor(CacheStoreProcessor(...))

# Use content hashing for cache keys
from app.cache import compute_content_hash
cache_key = compute_content_hash(content)
```

### 3. Processor Dependencies

Keep processors independent:

```python
# ✅ Good: Processor only depends on context
async def process(self, context):
    input_data = context.input_data
    # Use only input_data and previous results via context
    return result

# ❌ Bad: Processor depends on external state
async def process(self, context):
    global_state.process(context.input_data)  # Avoid globals
```

### 4. Async/Await

Always use async functions:

```python
# ✅ Good
async def process(self, context):
    result = await some_async_func()
    return result

# ❌ Bad - don't block
async def process(self, context):
    import time
    time.sleep(5)  # Blocks event loop!
    return result
```

### 5. Logging

Use structured logging:

```python
import logging

logger = logging.getLogger(__name__)

logger.info("Processing started", extra={
    "user_id": context.metadata.get("user_id"),
    "content_hash": input_data["content_hash"],
})
```

---

## Troubleshooting

### Issue: Processor not executing

**Solution**: Check if processor is enabled:

```python
config = ProcessorConfig(name="my_processor", enabled=True)
```

### Issue: Results not flowing to next processor

**Solution**: Ensure processors set results:

```python
# In processor
context.set_result("my_processor", result)

# In next processor
prev_result = context.get_result("my_processor")
```

### Issue: Cache not working

**Solution**: Verify content_hash is consistent:

```python
from app.cache import compute_content_hash

# Same input should produce same hash
hash1 = compute_content_hash("hello")
hash2 = compute_content_hash("hello")
assert hash1 == hash2  # ✅ True

# Different input produces different hash
hash3 = compute_content_hash("world")
assert hash1 != hash3  # ✅ True
```

### Issue: Timeout in processor

**Solution**: Check timeout configuration:

```python
config = ProcessorConfig(
    name="slow_processor",
    timeout_seconds=120  # Increase if needed
)
```

### Issue: LLM returning empty response

**Solution**: Check system prompt:

```python
system_prompt = "Your prompt must be clear and specific"
response = await generate_summary(content, system_prompt=system_prompt)

# Verify response is not empty
if not response or not response.strip():
    logger.warning("LLM returned empty response")
```

---

## Files to Remember

- **Framework Core**: `app/framework/base.py`
- **Built-in Processors**: `app/processors.py`
- **Use Cases**: `app/use_cases/*.py`
- **API Routes**: `app/api_extensions.py`
- **Examples**: `examples.py`

Happy building! 🚀
