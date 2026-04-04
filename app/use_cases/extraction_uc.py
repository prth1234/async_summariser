"""
Information extraction use case - extract key entities and data from content.
"""

from __future__ import annotations

import logging
from typing import Any

import redis.asyncio as aioredis

from app.framework.base import ProcessingPipeline, ProcessorConfig
from app.processors import FetchProcessor, LLMProcessor, CacheProcessor, CacheStoreProcessor
from app.cache import compute_content_hash

logger = logging.getLogger(__name__)


class ExtractionUseCase:
    """Use case for extracting key information from content."""

    def __init__(self, redis_client: aioredis.Redis | None = None):
        self.redis_client = redis_client

    async def execute(
        self,
        url: str | None = None,
        text: str | None = None,
        extraction_type: str = "entities",
        use_cache: bool = True,
    ) -> dict[str, Any]:
        """
        Execute the extraction pipeline.

        Args:
            url: URL to fetch and process
            text: Raw text to process
            extraction_type: Type of extraction ('entities', 'dates', 'contacts', 'custom')
            use_cache: Whether to use caching

        Returns:
            Dictionary with extracted data and metadata
        """
        if not url and not text:
            raise ValueError("Either 'url' or 'text' must be provided")

        content_hash = compute_content_hash(f"{url or text}:extract:{extraction_type}")
        input_data = {
            "url": url,
            "text": text,
            "content_hash": content_hash,
            "extraction_type": extraction_type,
        }

        pipeline = ProcessingPipeline("extraction")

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

        # Custom extraction processor
        class ExtractionProcessor(LLMProcessor):
            extraction_prompts = {
                "entities": "Extract all named entities (people, organizations, locations, dates) from the text. Format as a structured list.",
                "dates": "Extract all dates, time periods, and temporal references. Format chronologically.",
                "contacts": "Extract all contact information (emails, phone numbers, addresses, websites).",
                "relationships": "Extract relationships between entities mentioned in the text.",
            }

            async def process(self, context):
                from app.llm import generate_summary

                content = context.results.get("fetch") or context.input_data.get("text")
                extraction_type = context.input_data.get("extraction_type", "entities")
                system_prompt = self.extraction_prompts.get(
                    extraction_type,
                    "Extract and structure key information from the following content:"
                )

                logger.info("extracting_data extraction_type=%s", extraction_type)
                return await generate_summary(content, system_prompt=system_prompt)

        extraction_processor = ExtractionProcessor(
            ProcessorConfig(name="llm_extract", enabled=True, timeout_seconds=60)
        )
        pipeline.add_processor(extraction_processor)

        # Cache storage
        if use_cache and self.redis_client:
            cache_store = CacheStoreProcessor(
                ProcessorConfig(name="cache_store", enabled=True, timeout_seconds=5),
                self.redis_client,
            )
            pipeline.add_processor(cache_store)

        context = await pipeline.execute(input_data)

        if context.errors:
            logger.error("extraction_errors: %s", context.errors)
            raise Exception(f"Extraction failed: {context.errors[0]}")

        extracted_data = context.get_result("llm_extract")
        return {
            "extracted_data": extracted_data,
            "extraction_type": extraction_type,
            "content_hash": content_hash,
            "cached": context.get_result("cache_lookup") is not None,
        }
