from celery import Celery

from app.config import settings

celery_app = Celery(
    "summarizer",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.worker"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_soft_time_limit=settings.celery_task_soft_time_limit,
    task_time_limit=settings.celery_task_time_limit,
    result_expires=604_800,
    broker_connection_retry_on_startup=True,
    broker_transport_options={"visibility_timeout": 300},
    worker_concurrency=settings.celery_worker_concurrency,
)
