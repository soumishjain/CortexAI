from celery import Celery
from src.core.config import settings


celery_app = Celery(
    "cortexai",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["src.workers.tasks"]
)


celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    result_expires=86400,
    broker_connection_retry_on_startup=True,
    worker_prefetch_multiplier=1
)