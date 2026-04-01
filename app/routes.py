from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends
from sqlalchemy import desc, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache import compute_content_hash, get_cached_summary
from app.celery_app import celery_app
from app.database import get_db
from app.exceptions import NotFoundError
from app.models import Job, JobStatus
from app.redis_client import get_redis
from app.schemas import HealthResponse, ResultResponse, StatusResponse, SubmitRequest, SubmitResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/submit", response_model=SubmitResponse, status_code=202)
async def submit(
    body: SubmitRequest,
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
) -> SubmitResponse:
    raw_content = str(body.url) if body.url else (body.text or "")
    if not raw_content:
        # Should be handled by pydantic, but just in case
        job_id = str(uuid.uuid4())
        return SubmitResponse(job_id=job_id, status=JobStatus.FAILED)

    content_hash = compute_content_hash(raw_content)
    now = datetime.now(timezone.utc)

    # 1. Check for any existing job (active, completed, or RECENT failures)
    # Recent failures are returned to provide consistency and avoid spamming failing requests
    result = await db.execute(
        select(Job)
        .where(Job.content_hash == content_hash)
        .order_by(Job.created_at.desc())
        .limit(1)
    )
    existing = result.scalar_one_or_none()
    
    if existing:
        is_active = existing.status in (JobStatus.COMPLETED, JobStatus.QUEUED, JobStatus.PROCESSING)
        is_recent_failure = (
            existing.status == JobStatus.FAILED and 
            (datetime.now(timezone.utc) - existing.created_at).total_seconds() < 60
        )
        
        if is_active or is_recent_failure:
            logger.info("deduplicated_job content_hash=%s job_id=%s status=%s", content_hash, existing.id, existing.status)
            return SubmitResponse(job_id=existing.id, status=existing.status)

    # 2. Check Redis cache - handled as a fast-forward if DB was cleared or for speed
    cached = await get_cached_summary(redis, content_hash)
    if cached:
        job_id = cached.get("job_id") or str(uuid.uuid4())
        job = Job(
            id=job_id,
            status=JobStatus.COMPLETED,
            original_url=str(body.url) if body.url else None,
            raw_text=body.text,
            content_hash=content_hash,
            summary=cached.get("summary"),
            processing_time_ms=0,
            created_at=now,
            updated_at=now,
            completed_at=now,
        )
        db.add(job)
        await db.commit()
        logger.info("cache_hit_fallback job_id=%s", job_id)
        return SubmitResponse(job_id=job_id, status=JobStatus.COMPLETED)

    # 3. Truly new job - queue for processing
    job_id = str(uuid.uuid4())
    job = Job(
        id=job_id,
        status=JobStatus.QUEUED,
        original_url=str(body.url) if body.url else None,
        raw_text=body.text,
        content_hash=content_hash,
        created_at=now,
        updated_at=now,
    )
    db.add(job)
    await db.commit()
    celery_app.send_task("app.worker.process_job", args=[job_id])
    logger.info("job_queued job_id=%s", job_id)
    return SubmitResponse(job_id=job_id, status=JobStatus.QUEUED)


@router.get("/status/{job_id}", response_model=StatusResponse)
async def get_status(job_id: str, db: AsyncSession = Depends(get_db)) -> StatusResponse:
    job = await _get_job_or_404(db, job_id)
    return StatusResponse(job_id=job.id, status=job.status, created_at=job.created_at, updated_at=job.updated_at)


@router.get("/result/{job_id}", response_model=ResultResponse)
async def get_result(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
) -> ResultResponse:
    job = await _get_job_or_404(db, job_id)

    if job.status in (JobStatus.QUEUED, JobStatus.PROCESSING):
        return ResultResponse(
            job_id=job.id,
            original_url=job.original_url,
            summary=None,
            error_message=f"Job is {job.status.value} — check back shortly.",
            cached=False,
            processing_time_ms=None,
            created_at=job.created_at,
            completed_at=job.completed_at,
        )

    is_cached = False
    if job.content_hash:
        from app.cache import get_cached_summary as _get_cache
        is_cached = (await _get_cache(redis, job.content_hash)) is not None

    return ResultResponse(
        job_id=job.id,
        original_url=job.original_url,
        summary=job.summary,
        error_message=job.error_message,
        cached=is_cached,
        processing_time_ms=job.processing_time_ms,
        created_at=job.created_at,
        completed_at=job.completed_at,
    )


@router.get("/health", response_model=HealthResponse, include_in_schema=False)
async def health(
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
) -> HealthResponse:
    pg_status = "ok"
    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        pg_status = "error"

    redis_status = "ok"
    try:
        await redis.ping()
    except Exception:
        redis_status = "error"

    overall = "ok" if pg_status == "ok" and redis_status == "ok" else "degraded"
    return HealthResponse(status=overall, postgres=pg_status, redis=redis_status)


async def _get_job_or_404(db: AsyncSession, job_id: str) -> Job:
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if job is None:
        raise NotFoundError(f"Job '{job_id}' not found.")
    return job
