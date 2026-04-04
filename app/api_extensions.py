"""
API Routes Extension Examples - Add new endpoints for each use case.

To use these, add imports and routes to your app/routes.py file:

    from app.api_extensions import (
        router as extension_router,
        translate_router,
        extract_router,
        classify_router,
    )
    
    app.include_router(extension_router)
    app.include_router(translate_router)
    app.include_router(extract_router)
    app.include_router(classify_router)
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel

import redis.asyncio as aioredis
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.redis_client import get_redis
from app.use_cases import (
    SummarizationUseCase,
    TranslationUseCase,
    ExtractionUseCase,
    ClassificationUseCase,
)

logger = logging.getLogger(__name__)

# ============================================================================
# Data Models
# ============================================================================

class TranslateRequest(BaseModel):
    url: str | None = None
    text: str | None = None
    target_language: str = "Spanish"


class TranslateResponse(BaseModel):
    translation: str
    target_language: str
    content_hash: str


class ExtractRequest(BaseModel):
    url: str | None = None
    text: str | None = None
    extraction_type: str = "entities"  # entities, dates, contacts, relationships


class ExtractResponse(BaseModel):
    extracted_data: str
    extraction_type: str
    content_hash: str


class ClassifyRequest(BaseModel):
    url: str | None = None
    text: str | None = None
    categories: list[str] | None = None


class ClassifyResponse(BaseModel):
    classification: str
    categories: list[str]
    content_hash: str


# ============================================================================
# Translation Endpoint
# ============================================================================

translate_router = APIRouter(prefix="/api/v1", tags=["translation"])


@translate_router.post("/translate", response_model=TranslateResponse, status_code=200)
async def translate(
    body: TranslateRequest,
    redis: aioredis.Redis = Depends(get_redis),
) -> TranslateResponse:
    """
    Translate content to a target language.
    
    **Example:**
    ```json
    {
        "url": "https://example.com/article",
        "target_language": "Spanish"
    }
    ```
    """
    if not body.url and not body.text:
        raise ValueError("Either 'url' or 'text' must be provided")
    
    use_case = TranslationUseCase(redis)
    result = await use_case.execute(
        url=body.url,
        text=body.text,
        target_language=body.target_language,
        use_cache=True
    )
    
    return TranslateResponse(
        translation=result['translation'],
        target_language=result['target_language'],
        content_hash=result['content_hash'],
    )


# ============================================================================
# Information Extraction Endpoint
# ============================================================================

extract_router = APIRouter(prefix="/api/v1", tags=["extraction"])


@extract_router.post("/extract", response_model=ExtractResponse, status_code=200)
async def extract(
    body: ExtractRequest,
    redis: aioredis.Redis = Depends(get_redis),
) -> ExtractResponse:
    """
    Extract structured information from content.
    
    **Extraction Types:**
    - `entities` - Named entities (people, organizations, locations)
    - `dates` - Temporal references and time periods
    - `contacts` - Emails, phone numbers, addresses, websites
    - `relationships` - Connections between entities
    
    **Example:**
    ```json
    {
        "text": "John Smith works at Google in San Francisco",
        "extraction_type": "entities"
    }
    ```
    """
    if not body.url and not body.text:
        raise ValueError("Either 'url' or 'text' must be provided")
    
    use_case = ExtractionUseCase(redis)
    result = await use_case.execute(
        url=body.url,
        text=body.text,
        extraction_type=body.extraction_type,
        use_cache=True
    )
    
    return ExtractResponse(
        extracted_data=result['extracted_data'],
        extraction_type=result['extraction_type'],
        content_hash=result['content_hash'],
    )


# ============================================================================
# Content Classification Endpoint
# ============================================================================

classify_router = APIRouter(prefix="/api/v1", tags=["classification"])


@classify_router.post("/classify", response_model=ClassifyResponse, status_code=200)
async def classify(
    body: ClassifyRequest,
    redis: aioredis.Redis = Depends(get_redis),
) -> ClassifyResponse:
    """
    Classify content into predefined or custom categories.
    
    **Default Categories:**
    article, tutorial, news, blog, research, opinion, advertisement
    
    **Example with custom categories:**
    ```json
    {
        "url": "https://example.com/article",
        "categories": ["technical", "business", "personal"]
    }
    ```
    """
    if not body.url and not body.text:
        raise ValueError("Either 'url' or 'text' must be provided")
    
    use_case = ClassificationUseCase(redis)
    result = await use_case.execute(
        url=body.url,
        text=body.text,
        categories=body.categories,
        use_cache=True
    )
    
    return ClassifyResponse(
        classification=result['classification'],
        categories=result['categories'],
        content_hash=result['content_hash'],
    )


# ============================================================================
# Combined Router for Export
# ============================================================================

router = APIRouter(tags=["framework"])

@router.get("/api/v1/info", status_code=200)
async def framework_info() -> dict[str, Any]:
    """Get information about available use cases and framework."""
    return {
        "framework": "Async Processing Framework",
        "version": "1.0.0",
        "use_cases": [
            {
                "name": "summarization",
                "endpoint": "POST /submit",
                "description": "Summarize content from URL or text"
            },
            {
                "name": "translation",
                "endpoint": "POST /api/v1/translate",
                "description": "Translate content to target language"
            },
            {
                "name": "extraction",
                "endpoint": "POST /api/v1/extract",
                "description": "Extract entities, dates, contacts from content"
            },
            {
                "name": "classification",
                "endpoint": "POST /api/v1/classify",
                "description": "Classify content into custom categories"
            }
        ],
        "processors": [
            "CacheProcessor",
            "FetchProcessor",
            "LLMProcessor",
            "CacheStoreProcessor",
        ]
    }
