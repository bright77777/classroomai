"""Celery app + beat schedule."""
from celery import Celery
from celery.schedules import schedule

from app.config import settings

celery_app = Celery(
    "classroomai",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    broker_connection_retry_on_startup = True,
    include=[
        "app.tasks.aggregation_task",
        "app.tasks.report_task",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
)

celery_app.conf.beat_schedule = {
    "flush-30s-windows": {
        "task": "app.tasks.aggregation_task.flush_30s_windows",
        "schedule": schedule(run_every=30.0),
    },
    "evaluate-alerts": {
        "task": "app.tasks.aggregation_task.evaluate_alerts",
        "schedule": schedule(run_every=30.0),
    },
}
