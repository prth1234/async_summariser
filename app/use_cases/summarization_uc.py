"""
Summarization use case - extract and summarize content from URLs or text.
"""

from __future__ import annotations

import logging
from typing import Any

import redis.asyncio as aioredis

from app.framework.base import ProcessingPipeline, ProcessorConfig
from app.processors import FetchProcessor, LLMProcessor, CacheProcessor, CacheStoreProcessor
from app.cache import compute_content_hash

logger = logging.getLogger(__name__)


class SummarizationUseCase:
    """Use case for summarizing content from URLs or raw text."""

    def __init__(self, redis_client: aioredis.Redis | None = None):
        self.redis_client = redis_client

    async def execute(
        self,
        url: str | None = None,
        text: str | None = None,
        use_cache: bool = True,
    ) -> dict[str, Any]:
        """
        Execute the summarization pipeline.

        Args:
            url: URL to fetch and summarize
            text: Raw text to summarize
            use_cache: Whether to use caching

        Returns:
            Dictionary with 'summary' and metadata
        """
        if not url and not text:
            raise ValueError("Either 'url' or 'text' must be provided")

        content_hash = compute_content_hash(str(url or text))
        input_data = {"url": url, "text": text, "content_hash": content_hash}

        pipeline = ProcessingPipeline("summarization")

        # Add cache lookup if enabled
        if use_cache and self.redis_client:
            cache_processor = CacheProcessor(
                ProcessorConfig(name="cache_lookup", enabled=True, timeout_seconds=5),
                self.redis_client,
            )
            pipeline.add_processor(cache_processor)

        # Add fetch processor
        fetch_processor = FetchProcessor(
            ProcessorConfig(name="fetch", enabled=True, timeout_seconds=30)
        )
        pipeline.add_processor(fetch_processor)

        # Add LLM processor
        llm_processor = LLMProcessor(
            ProcessorConfig(name="llm_summarize", enabled=True, timeout_seconds=60)
        )
        pipeline.add_processor(llm_processor)

        # Add cache storage if enabled
        if use_cache and self.redis_client:
            cache_store = CacheStoreProcessor(
                ProcessorConfig(name="cache_store", enabled=True, timeout_seconds=5),
                self.redis_client,
            )
            pipeline.add_processor(cache_store)

        context = await pipeline.execute(input_data)

        if context.errors:
            logger.error("summarization_errors: %s", context.errors)
            raise Exception(f"Summarization failed: {context.errors[0]}")

        summary = context.get_result("llm_summarize")
        return {
            "summary": summary,
            "content_hash": content_hash,
            "cached": context.get_result("cache_lookup") is not None,
        }
