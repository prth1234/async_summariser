import hashlib
import json
import logging

import redis.asyncio as aioredis

from app.config import settings

logger = logging.getLogger(__name__)

_CACHE_PREFIX = "summary:v1:"


def _cache_key(content_hash: str) -> str:
    return f"{_CACHE_PREFIX}{content_hash}"


def compute_content_hash(content: str) -> str:
    normalised = content.strip().lower()
    return hashlib.sha256(normalised.encode("utf-8")).hexdigest()


async def get_cached_summary(redis: aioredis.Redis, content_hash: str) -> dict | None:
    raw = await redis.get(_cache_key(content_hash))
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        logger.warning("corrupt_cache_entry hash=%s", content_hash)
        await redis.delete(_cache_key(content_hash))
        return None


async def set_cached_summary(
    redis: aioredis.Redis,
    content_hash: str,
    payload: dict,
    ttl: int = settings.cache_ttl_seconds,
) -> None:
    key = _cache_key(content_hash)
    serialised = json.dumps(payload, default=str)
    set_ok = await redis.set(key, serialised, ex=ttl, nx=True)
    if not set_ok:
        await redis.expire(key, ttl)


async def invalidate_cache(redis: aioredis.Redis, content_hash: str) -> None:
    await redis.delete(_cache_key(content_hash))
