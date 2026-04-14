"""Celery application configuration."""
from celery import Celery

from app.config import settings

celery_app = Celery(
    "financial_extraction",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    # Serialization
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",

    # Timezone
    timezone="Asia/Ho_Chi_Minh",
    enable_utc=True,

    # Worker settings
    worker_prefetch_multiplier=1,      # Process one task at a time (Docling is heavy)
    worker_max_tasks_per_child=10,     # Restart worker after 10 tasks (prevent memory leak)
    worker_max_memory_per_child=3_500_000,  # 3.5 GB limit

    # Task settings
    task_track_started=True,
    task_time_limit=600,               # Hard limit: 10 minutes per task
    task_soft_time_limit=300,          # Soft limit: 5 minutes

    # Retry
    task_acks_late=True,
    task_reject_on_worker_lost=True,

    # Result
    result_expires=3600,               # Results expire after 1 hour
)

# Auto-discover tasks in app.workers
celery_app.autodiscover_tasks(["app.workers"])
