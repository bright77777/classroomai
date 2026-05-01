"""Async PDF/CSV generation tasks."""
import asyncio
import logging
import uuid
from pathlib import Path

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)

REPORTS_DIR = Path("/tmp/classroomai_reports")
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


@celery_app.task(bind=True, name="app.tasks.report_task.generate_session_pdf")
def generate_session_pdf(self, session_id: str) -> dict:
    from app.utils.pdf_generator import generate_session_report

    out = REPORTS_DIR / f"rapport_seance_{session_id}.pdf"
    try:
        asyncio.run(generate_session_report(uuid.UUID(session_id), out))
        return {"status": "completed", "path": str(out)}
    except Exception as exc:  # pragma: no cover
        logger.exception("generate_session_pdf failed: %s", exc)
        return {"status": "failed", "error": str(exc)}


@celery_app.task(bind=True, name="app.tasks.report_task.generate_orientation_pdf")
def generate_orientation_pdf(self, student_id: str) -> dict:
    from app.utils.pdf_generator import generate_orientation_report

    out = REPORTS_DIR / f"rapport_orientation_{student_id}.pdf"
    try:
        asyncio.run(generate_orientation_report(uuid.UUID(student_id), out))
        return {"status": "completed", "path": str(out)}
    except Exception as exc:  # pragma: no cover
        logger.exception("generate_orientation_pdf failed: %s", exc)
        return {"status": "failed", "error": str(exc)}


@celery_app.task(bind=True, name="app.tasks.report_task.generate_session_csv")
def generate_session_csv(self, session_id: str) -> dict:
    from app.utils.pdf_generator import generate_session_csv as _csv

    out = REPORTS_DIR / f"rapport_seance_{session_id}.csv"
    try:
        asyncio.run(_csv(uuid.UUID(session_id), out))
        return {"status": "completed", "path": str(out)}
    except Exception as exc:  # pragma: no cover
        logger.exception("generate_session_csv failed: %s", exc)
        return {"status": "failed", "error": str(exc)}
