"""Reports router — async PDF/CSV generation via Celery, then download."""
from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse

from app.models.user import User
from app.utils.rbac import get_current_user

router = APIRouter(prefix="/reports", tags=["reports"])

REPORTS_DIR = Path("/tmp/classroomai_reports")
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def _enqueue_or_run(func_name: str, *args) -> str:
    """Enqueue Celery task; if broker unavailable, fall back to inline async run.

    Returns a task_id (Celery id, or a synthesized one for inline runs).
    """
    try:
        from app.tasks import report_task

        task = getattr(report_task, func_name).delay(*args)
        return task.id
    except Exception:
        # Inline fallback (synchronous, for environments without Celery worker)
        import asyncio
        from app.utils import pdf_generator

        if func_name == "generate_session_pdf":
            out = REPORTS_DIR / f"rapport_seance_{args[0]}.pdf"
            asyncio.run(pdf_generator.generate_session_report(uuid.UUID(args[0]), out))
        elif func_name == "generate_orientation_pdf":
            out = REPORTS_DIR / f"rapport_orientation_{args[0]}.pdf"
            asyncio.run(pdf_generator.generate_orientation_report(uuid.UUID(args[0]), out))
        elif func_name == "generate_session_csv":
            out = REPORTS_DIR / f"rapport_seance_{args[0]}.csv"
            asyncio.run(pdf_generator.generate_session_csv(uuid.UUID(args[0]), out))
        return str(out.name)


@router.post("/session/{sid}/pdf")
async def session_pdf(
    sid: uuid.UUID, _: User = Depends(get_current_user)
) -> dict:
    task_id = _enqueue_or_run("generate_session_pdf", str(sid))
    return {"task_id": task_id, "filename": f"rapport_seance_{sid}.pdf"}


@router.post("/session/{sid}/csv")
async def session_csv(
    sid: uuid.UUID, _: User = Depends(get_current_user)
) -> dict:
    task_id = _enqueue_or_run("generate_session_csv", str(sid))
    return {"task_id": task_id, "filename": f"rapport_seance_{sid}.csv"}


@router.post("/student/{sid}/orientation/pdf")
async def orientation_pdf(
    sid: uuid.UUID, _: User = Depends(get_current_user)
) -> dict:
    task_id = _enqueue_or_run("generate_orientation_pdf", str(sid))
    return {"task_id": task_id, "filename": f"rapport_orientation_{sid}.pdf"}


@router.get("/task/{task_id}")
async def task_status(task_id: str, _: User = Depends(get_current_user)) -> dict:
    try:
        from app.tasks.celery_app import celery_app

        result = celery_app.AsyncResult(task_id)
        ready = result.ready()
        info = result.result if ready else None
        return {
            "task_id": task_id,
            "status": result.status,
            "ready": ready,
            "result": info,
        }
    except Exception:
        return {"task_id": task_id, "status": "UNKNOWN", "ready": True}


@router.get("/download/{filename}")
async def download(filename: str, _: User = Depends(get_current_user)) -> FileResponse:
    # Defensive path containment
    safe = Path(filename).name
    path = REPORTS_DIR / safe
    if not path.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Fichier introuvable")
    media = "application/pdf" if path.suffix == ".pdf" else "text/csv"
    return FileResponse(path, media_type=media, filename=safe)
