"""Dashboard overview router."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.camera.stream_manager import stream_manager
from app.database import get_db
from app.models.camera import Camera
from app.models.session import ClassSession, SessionStatus
from app.models.student import Student
from app.models.user import User
from app.schemas.alert import AlertOut
from app.services.alert_service import list_recent_alerts
from app.utils.rbac import get_current_user, require_psychologist_or_admin

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/overview")
async def overview(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict:
    active = await db.execute(
        select(func.count())
        .select_from(ClassSession)
        .where(ClassSession.status == SessionStatus.active)
    )
    cameras_total = await db.execute(select(func.count()).select_from(Camera))
    students_total = await db.execute(select(func.count()).select_from(Student))

    statuses = stream_manager.list_status()
    online = sum(1 for s in statuses.values() if s.get("online"))

    return {
        "active_sessions": active.scalar_one(),
        "cameras_total": cameras_total.scalar_one(),
        "cameras_online": online,
        "students_enrolled": students_total.scalar_one(),
    }


@router.get("/alerts", response_model=list[AlertOut])
async def alerts(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_psychologist_or_admin),
) -> list[AlertOut]:
    items = await list_recent_alerts(db, limit=100)
    return [AlertOut.model_validate(a) for a in items]
