"""Session lifecycle router."""
from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.session import SessionStatus
from app.models.user import User, UserRole
from app.schemas.session import SessionCreate, SessionLiveSnapshot, SessionOut
from app.services import session_service
from app.utils.rbac import get_current_user, require_teacher_or_admin

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("/", response_model=SessionOut, status_code=status.HTTP_201_CREATED)
async def create_session(
    payload: SessionCreate,
    db: AsyncSession = Depends(get_db),
    teacher: User = Depends(require_teacher_or_admin),
) -> SessionOut:
    s = await session_service.start_session(db, payload, teacher)
    return SessionOut.model_validate(s)


@router.get("/", response_model=list[SessionOut])
async def list_sessions(
    status_filter: SessionStatus | None = Query(default=None, alias="status"),
    subject: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[SessionOut]:
    items = await session_service.list_sessions(db, status_filter, subject)
    return [SessionOut.model_validate(i) for i in items]


@router.get("/{sid}", response_model=SessionOut)
async def get_session(
    sid: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> SessionOut:
    s = await session_service.get_session(db, sid)
    if not s:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Séance introuvable")
    return SessionOut.model_validate(s)


@router.put("/{sid}/end", response_model=SessionOut)
async def end_session(
    sid: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_teacher_or_admin),
) -> SessionOut:
    s = await session_service.get_session(db, sid)
    if not s:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Séance introuvable")
    if user.role != UserRole.admin and s.teacher_id != user.id:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, detail="Vous n'êtes pas l'enseignant de cette séance"
        )
    s = await session_service.end_session(db, s)
    return SessionOut.model_validate(s)


@router.put("/{sid}/pause", response_model=SessionOut)
async def pause_session(
    sid: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_teacher_or_admin),
) -> SessionOut:
    s = await session_service.get_session(db, sid)
    if not s:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Séance introuvable")
    if user.role != UserRole.admin and s.teacher_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Permissions insuffisantes")
    s = await session_service.pause_session(db, s)
    return SessionOut.model_validate(s)


@router.put("/{sid}/resume", response_model=SessionOut)
async def resume_session(
    sid: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_teacher_or_admin),
) -> SessionOut:
    s = await session_service.get_session(db, sid)
    if not s:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Séance introuvable")
    if user.role != UserRole.admin and s.teacher_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Permissions insuffisantes")
    s = await session_service.resume_session(db, s)
    return SessionOut.model_validate(s)


@router.get("/{sid}/live", response_model=SessionLiveSnapshot)
async def live_snapshot(
    sid: uuid.UUID,
    _: User = Depends(get_current_user),
) -> SessionLiveSnapshot:
    """REST fallback for clients that cannot use WebSocket."""
    from datetime import datetime, timezone

    students: list[dict] = []
    try:
        redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)
        keys = await redis.keys(f"live:{sid}:*")
        for k in keys:
            raw = await redis.get(k)
            if raw:
                try:
                    students.append(json.loads(raw))
                except json.JSONDecodeError:
                    continue
        await redis.close()
    except Exception:
        pass

    return SessionLiveSnapshot(
        session_id=sid,
        students=students,
        class_summary={},
        timestamp=datetime.now(timezone.utc),
    )
