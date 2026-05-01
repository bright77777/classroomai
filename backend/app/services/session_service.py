"""Class session service: lifecycle (start/pause/resume/end)."""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.session import ClassSession, SessionStatus
from app.models.user import User
from app.schemas.session import SessionCreate

logger = logging.getLogger(__name__)


async def start_session(
    db: AsyncSession, payload: SessionCreate, teacher: User
) -> ClassSession:
    session = ClassSession(
        subject=payload.subject,
        teacher_id=teacher.id,
        camera_ids=payload.camera_ids,
        started_at=datetime.now(timezone.utc),
        status=SessionStatus.active,
        notes=payload.notes,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)

    # Start vision pipelines for each camera
    try:
        from app.vision.identifier import face_identifier
        from app.vision.pipeline import pipeline_runner

        await face_identifier.load_embeddings()
        for cam_id in payload.camera_ids:
            pipeline_runner.start(str(session.id), str(cam_id))
    except Exception as exc:
        logger.exception("Failed to start vision pipeline: %s", exc)

    return session


async def list_sessions(
    db: AsyncSession,
    status_filter: Optional[SessionStatus] = None,
    subject: Optional[str] = None,
) -> list[ClassSession]:
    stmt = select(ClassSession)
    if status_filter is not None:
        stmt = stmt.where(ClassSession.status == status_filter)
    if subject:
        stmt = stmt.where(ClassSession.subject == subject)
    stmt = stmt.order_by(ClassSession.started_at.desc())
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def get_session(db: AsyncSession, session_id: uuid.UUID) -> ClassSession | None:
    res = await db.execute(select(ClassSession).where(ClassSession.id == session_id))
    return res.scalar_one_or_none()


async def end_session(db: AsyncSession, session: ClassSession) -> ClassSession:
    session.status = SessionStatus.completed
    session.ended_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(session)

    # Flush remaining buffer BEFORE stopping pipelines, then compute summary.
    try:
        from app.vision.aggregator import compute_session_summary, flush_window
        from app.vision.pipeline import pipeline_runner

        pipeline_runner.stop(str(session.id))
        written = await flush_window(0)
        logger.info("end_session %s: flushed %d Metric30s rows", session.id, written)
        summarized = await compute_session_summary(session.id)
        logger.info("end_session %s: wrote %d session summaries", session.id, summarized)
    except Exception as exc:
        logger.exception("Failed to finalize session %s: %s", session.id, exc)

    return session


async def pause_session(db: AsyncSession, session: ClassSession) -> ClassSession:
    session.status = SessionStatus.paused
    await db.commit()
    await db.refresh(session)
    try:
        from app.vision.pipeline import pipeline_runner
        pipeline_runner.stop(str(session.id))
    except Exception as exc:
        logger.exception("Failed to pause session %s: %s", session.id, exc)
    return session


async def resume_session(db: AsyncSession, session: ClassSession) -> ClassSession:
    session.status = SessionStatus.active
    await db.commit()
    await db.refresh(session)
    try:
        from app.vision.identifier import face_identifier
        from app.vision.pipeline import pipeline_runner

        await face_identifier.load_embeddings()
        for cam_id in session.camera_ids:
            pipeline_runner.start(str(session.id), str(cam_id))
    except Exception as exc:
        logger.exception("Failed to resume session %s: %s", session.id, exc)
    return session
