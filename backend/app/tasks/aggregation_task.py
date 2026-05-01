"""Periodic aggregation + alert evaluation tasks."""
import asyncio
import logging

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.aggregation_task.flush_30s_windows")
def flush_30s_windows() -> int:
    from app.vision.aggregator import flush_window

    try:
        return asyncio.run(flush_window(30))
    except Exception as exc:  # pragma: no cover
        logger.exception("flush_30s_windows failed: %s", exc)
        return 0


@celery_app.task(name="app.tasks.aggregation_task.evaluate_alerts")
def evaluate_alerts() -> int:
    from app.services.alert_service import scan_recent_metrics_for_alerts

    try:
        return asyncio.run(scan_recent_metrics_for_alerts())
    except Exception as exc:  # pragma: no cover
        logger.exception("evaluate_alerts failed: %s", exc)
        return 0


@celery_app.task(name="app.tasks.aggregation_task.compute_summary")
def compute_summary(session_id: str) -> int:
    from app.vision.aggregator import compute_session_summary
    import uuid

    try:
        return asyncio.run(compute_session_summary(uuid.UUID(session_id)))
    except Exception as exc:  # pragma: no cover
        logger.exception("compute_summary failed: %s", exc)
        return 0
