"""
Content classification use case - classify content into categories.
"""

from __future__ import annotations

import logging
from typing import Any

import redis.asyncio as aioredis

from app.framework.base import ProcessingPipeline, ProcessorConfig
from app.processors import FetchProcessor, LLMProcessor, CacheProcessor, CacheStoreProcessor
from app.cache import compute_content_hash

logger = logging.getLogger(__name__)


class ClassificationUseCase:
    """Use case for classifying content into categories."""

    def __init__(self, redis_client: aioredis.Redis | None = None):
        self.redis_client = redis_client

    async def execute(
        self,
        url: str | None = None,
        text: str | None = None,
        categories: list[str] | None = None,
        use_cache: bool = True,
    ) -> dict[str, Any]:
        """
        Execute the classification pipeline.

        Args:
            url: URL to fetch and classify
            text: Raw text to classify
            categories: List of categories to classify into (e.g., ['news', 'blog', 'research', 'tutorial'])
            use_cache: Whether to use caching

        Returns:
            Dictionary with classification results and confidence
        """
        if not url and not text:
            raise ValueError("Either 'url' or 'text' must be provided")

        if not categories:
            categories = ["article", "tutorial", "news", "blog", "research", "opinion", "advertisement"]

        content_hash = compute_content_hash(f"{url or text}:classify:{':'.join(categories)}")
        input_data = {
            "url": url,
            "text": text,
            "content_hash": content_hash,
            "categories": categories,
        }

        pipeline = ProcessingPipeline("classification")

        # Cache lookup
        if use_cache and self.redis_client:
            cache_processor = CacheProcessor(
                ProcessorConfig(name="cache_lookup", enabled=True, timeout_seconds=5),
                self.redis_client,
            )
            pipeline.add_processor(cache_processor)

        # Fetch processor
        fetch_processor = FetchProcessor(
            ProcessorConfig(name="fetch", enabled=True, timeout_seconds=30)
        )
        pipeline.add_processor(fetch_processor)

        # Custom classification processor
        class ClassificationProcessor(LLMProcessor):
            async def process(self, context):
                from app.llm import generate_summary

                content = context.results.get("fetch") or context.input_data.get("text")
                categories_str = ", ".join(context.input_data.get("categories", []))
                system_prompt = (
                    f"Classify the following content into ONE of these categories: {categories_str}. "
                    "Respond with ONLY the category name and a confidence score (0-100)."
                )

                logger.info("classifying_content categories_count=%d", len(context.input_data.get("categories", [])))
                return await generate_summary(content, system_prompt=system_prompt)

        classification_processor = ClassificationProcessor(
            ProcessorConfig(name="llm_classify", enabled=True, timeout_seconds=60)
        )
        pipeline.add_processor(classification_processor)

        # Cache storage
        if use_cache and self.redis_client:
            cache_store = CacheStoreProcessor(
                ProcessorConfig(name="cache_store", enabled=True, timeout_seconds=5),
                self.redis_client,
            )
            pipeline.add_processor(cache_store)

        context = await pipeline.execute(input_data)

        if context.errors:
            logger.error("classification_errors: %s", context.errors)
            raise Exception(f"Classification failed: {context.errors[0]}")

        classification_result = context.get_result("llm_classify")
        return {
            "classification": classification_result,
            "categories": categories,
            "content_hash": content_hash,
            "cached": context.get_result("cache_lookup") is not None,
        }
