from celery import Celery
from backend.app.config import settings

celery = Celery(
    "flash_platform",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "backend.app.tasks",
        "backend.app.tasks.cleanup",
        "backend.app.tasks.resume",
    ],
)

celery.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
)

# from celery import Celery

# celery = Celery(
#     "flashplatform",
#     broker="redis://localhost:6379/0",
#     backend="redis://localhost:6379/1",
#     include=["backend.app.tasks"],
# )

# celery.conf.update(
#     task_serializer="json",
#     result_serializer="json",
#     accept_content=["json"],
#     task_time_limit=3600,          # hard kill after 1h
#     task_soft_time_limit=3300,     # raise SoftTimeLimitExceeded at 55m
#     task_track_started=True,
#     worker_prefetch_multiplier=1,  # long tasks: one at a time
#     task_acks_late=True,
# )