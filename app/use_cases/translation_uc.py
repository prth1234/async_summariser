"""
Translation use case - translate content to a target language.
"""

from __future__ import annotations

import logging
from typing import Any

import redis.asyncio as aioredis

from app.framework.base import ProcessingPipeline, ProcessorConfig
from app.processors import FetchProcessor, LLMProcessor, CacheProcessor, CacheStoreProcessor
from app.cache import compute_content_hash

logger = logging.getLogger(__name__)


class TranslationUseCase:
    """Use case for translating content."""

    def __init__(self, redis_client: aioredis.Redis | None = None):
        self.redis_client = redis_client

    async def execute(
        self,
        url: str | None = None,
        text: str | None = None,
        target_language: str = "Spanish",
        use_cache: bool = True,
    ) -> dict[str, Any]:
        """
        Execute the translation pipeline.

        Args:
            url: URL to fetch and translate
            text: Raw text to translate
            target_language: Target language for translation
            use_cache: Whether to use caching

        Returns:
            Dictionary with 'translation' and metadata
        """
        if not url and not text:
            raise ValueError("Either 'url' or 'text' must be provided")

        content_hash = compute_content_hash(f"{url or text}:{target_language}")
        input_data = {
            "url": url,
            "text": text,
            "content_hash": content_hash,
            "target_language": target_language,
        }

        pipeline = ProcessingPipeline("translation")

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

        # Add custom LLM processor for translation
        class TranslationProcessor(LLMProcessor):
            async def process(self, context):
                from app.llm import generate_summary

                content = context.results.get("fetch") or context.input_data.get("text")
                system_prompt = f"Translate the following content to {context.input_data['target_language']} while preserving meaning and tone."

                logger.info("translating content target_language=%s", context.input_data["target_language"])
                return await generate_summary(content, system_prompt=system_prompt)

        llm_processor = TranslationProcessor(
            ProcessorConfig(name="llm_translate", enabled=True, timeout_seconds=60)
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
            logger.error("translation_errors: %s", context.errors)
            raise Exception(f"Translation failed: {context.errors[0]}")

        translation = context.get_result("llm_translate")
        return {
            "translation": translation,
            "target_language": target_language,
            "content_hash": content_hash,
            "cached": context.get_result("cache_lookup") is not None,
        }
