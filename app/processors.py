"""
Common processor components for content fetching, LLM processing, and caching.
"""

from __future__ import annotations

import logging

import redis.asyncio as aioredis

from app.framework.base import PipelineProcessor, ProcessingContext, ProcessorConfig

logger = logging.getLogger(__name__)


class CacheProcessor(PipelineProcessor[str, dict | None]):
    """
    Cache lookup and storage processor.

    Input: content_hash (str)
    Output: cached data (dict) or None
    """

    def __init__(self, config: ProcessorConfig, redis_client: aioredis.Redis):
        super().__init__(config)
        self.redis = redis_client

    async def process(self, context: ProcessingContext) -> dict | None:
        """Check cache for existing result."""
        content_hash = context.input_data.get("content_hash")
        if not content_hash:
            return None

        try:
            cached = await self.redis.get(f"cache:{content_hash}")
            if cached:
                logger.info("cache_hit content_hash=%s", content_hash)
                import json

                return json.loads(cached)
        except Exception as exc:
            logger.warning("cache_lookup_error: %s", exc)

        return None


class FetchProcessor(PipelineProcessor[dict, str]):
    """
    Content fetching processor - fetches URL or uses provided text.

    Input: {"url": str, "text": str}
    Output: fetched/cleaned content (str)
    """

    def __init__(self, config: ProcessorConfig):
        super().__init__(config)

    async def process(self, context: ProcessingContext) -> str:
        """Fetch content from URL or use provided text."""
        from app.fetcher import fetch_url_content

        input_data = context.input_data
        url = input_data.get("url")
        text = input_data.get("text")

        if url:
            logger.info("fetch_processor fetching_url url=%s", url)
            return await fetch_url_content(url)
        elif text:
            logger.info("fetch_processor using_provided_text")
            return text
        else:
            raise ValueError("Either 'url' or 'text' must be provided")


class LLMProcessor(PipelineProcessor[dict, str]):
    """
    LLM processing processor.

    Input: {"content": str, "system_prompt": str, "task": str}
    Output: LLM response (str)
    """

    system_prompts = {
        "summarize": (
            "You are an expert summarisation assistant. "
            "Given the following article or document, produce a clear, concise, and accurate summary "
            "that captures the key points, main arguments, and important conclusions. "
            "Write in plain English. Use paragraphs — no bullet lists. "
            "Aim for 3–5 sentences unless the content is very long, in which case up to 10 sentences is acceptable."
        ),
        "translate": (
            "You are a professional translator. Translate the following content to {target_language} "
            "while preserving the original meaning, tone, and formatting. Be accurate and natural."
        ),
        "extract": (
            "You are an expert information extractor. Extract key entities, facts, and structured data "
            "from the following content. Organize the extracted information clearly."
        ),
        "classify": (
            "You are an expert content classifier. Analyze the following content and classify it into "
            "appropriate categories. Provide reasoning for your classification."
        ),
    }

    def __init__(self, config: ProcessorConfig):
        super().__init__(config)

    async def process(self, context: ProcessingContext) -> str:
        """Process content with LLM."""
        from app.llm import generate_summary

        input_data = context.input_data
        content = input_data.get("content")
        task = input_data.get("task", "summarize")
        custom_prompt = input_data.get("system_prompt")

        if not content:
            raise ValueError("'content' must be provided")

        system_prompt = custom_prompt or self.system_prompts.get(task, self.system_prompts["summarize"])

        logger.info("llm_processor processing_content task=%s", task)
        return await generate_summary(content, system_prompt=system_prompt)


class CacheStoreProcessor(PipelineProcessor[dict, bool]):
    """
    Cache storage processor.

    Input: {"content_hash": str, "data": dict}
    Output: success (bool)
    """

    def __init__(self, config: ProcessorConfig, redis_client: aioredis.Redis, ttl_seconds: int = 86400):
        super().__init__(config)
        self.redis = redis_client
        self.ttl_seconds = ttl_seconds

    async def process(self, context: ProcessingContext) -> bool:
        """Store data in cache."""
        input_data = context.input_data
        content_hash = input_data.get("content_hash")
        data = input_data.get("data")

        if not content_hash or not data:
            return False

        try:
            import json

            await self.redis.setex(
                f"cache:{content_hash}",
                self.ttl_seconds,
                json.dumps(data),
            )
            logger.info("cache_stored content_hash=%s", content_hash)
            return True
        except Exception as exc:
            logger.warning("cache_store_error: %s", exc)
            return False
