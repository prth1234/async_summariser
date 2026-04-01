from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timezone

import redis.asyncio as aioredis
from celery import Task
from celery.exceptions import SoftTimeLimitExceeded
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.cache import compute_content_hash, get_cached_summary, set_cached_summary
from app.celery_app import celery_app
from app.config import settings
from app.exceptions import FetchError, LLMError
from app.fetcher import fetch_url_content
from app.llm import generate_summary
from app.models import Job, JobStatus

logger = logging.getLogger(__name__)


def _make_session_factory() -> async_sessionmaker:
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    return async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False, autoflush=False)


def _make_redis() -> aioredis.Redis:
    return aioredis.from_url(
        settings.redis_url,
        encoding="utf-8",
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
        retry_on_timeout=True,
    )


@celery_app.task(name="app.worker.process_job", bind=True, max_retries=0)
def process_job(self: Task, job_id: str) -> dict:
    return asyncio.run(_async_process_job(job_id))


async def _async_process_job(job_id: str) -> dict:
    start_ts = time.perf_counter()
    AsyncSession_ = _make_session_factory()
    redis = _make_redis()

    async with AsyncSession_() as session:
        result = await session.execute(select(Job).where(Job.id == job_id))
        job: Job | None = result.scalar_one_or_none()

        if job is None:
            logger.error("job_not_found job_id=%s", job_id)
            return {"status": "not_found"}

        if job.status not in (JobStatus.QUEUED,):
            logger.warning("job_already_processed job_id=%s status=%s", job_id, job.status)
            return {"status": "skipped"}

        job.status = JobStatus.PROCESSING
        job.updated_at = datetime.now(timezone.utc)
        await session.commit()
        logger.info("job_processing job_id=%s", job_id)

        try:
            content_hash = job.content_hash or compute_content_hash(job.original_url or job.raw_text or "")
            cached = await get_cached_summary(redis, content_hash)

            if cached:
                summary = cached["summary"]
                logger.info("worker_cache_hit job_id=%s", job_id)
            else:
                content = await fetch_url_content(job.original_url) if job.original_url else (job.raw_text or "")
                summary = await generate_summary(content)
                await set_cached_summary(redis, content_hash, {"summary": summary, "job_id": job_id})

            elapsed_ms = int((time.perf_counter() - start_ts) * 1000)
            now = datetime.now(timezone.utc)
            job.status = JobStatus.COMPLETED
            job.summary = summary
            job.content_hash = content_hash
            job.processing_time_ms = elapsed_ms
            job.updated_at = now
            job.completed_at = now
            await session.commit()
            logger.info("job_completed job_id=%s elapsed_ms=%d", job_id, elapsed_ms)
            return {"status": "completed", "elapsed_ms": elapsed_ms}

        except SoftTimeLimitExceeded:
            await _mark_failed(session, job, "Processing exceeded the time limit.")
            raise

        except FetchError as exc:
            await _mark_failed(session, job, str(exc))
            return {"status": "failed", "error": str(exc)}

        except LLMError as exc:
            await _mark_failed(session, job, str(exc))
            return {"status": "failed", "error": str(exc)}

        except Exception as exc:
            logger.exception("job_unexpected_error job_id=%s", job_id)
            await _mark_failed(session, job, f"Unexpected error: {type(exc).__name__}")
            return {"status": "failed", "error": str(exc)}


async def _mark_failed(session: AsyncSession, job: Job, reason: str) -> None:
    now = datetime.now(timezone.utc)
    job.status = JobStatus.FAILED
    job.error_message = reason
    job.updated_at = now
    job.completed_at = now
    try:
        await session.commit()
    except Exception:
        await session.rollback()
        logger.exception("failed_to_mark_job_failed job_id=%s", job.id)
    logger.error("job_failed job_id=%s reason=%s", job.id, reason)
