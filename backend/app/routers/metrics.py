"""Metrics & analytics router."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.metric import (
    Metric30sOut,
    OrientationReportOut,
    SubjectProfileOut,
)
from app.services import metric_service
from app.utils.rbac import (
    get_current_user,
    require_counselor_or_admin,
)

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.get("/session/{sid}", response_model=list[Metric30sOut])
async def session_metrics(
    sid: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[Metric30sOut]:
    rows = await metric_service.list_session_metrics(db, sid)
    return [Metric30sOut.model_validate(r) for r in rows]


@router.get("/session/{sid}/timeline")
async def session_timeline(
    sid: uuid.UUID,
    bucket_seconds: int = 60,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[dict]:
    return await metric_service.session_timeline(db, sid, bucket_seconds)


@router.get("/student/{sid}/sessions")
async def student_sessions(
    sid: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[dict]:
    return await metric_service.student_sessions_summary(db, sid)


@router.get("/student/{sid}/profile", response_model=list[SubjectProfileOut])
async def student_profile(
    sid: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[SubjectProfileOut]:
    items = await metric_service.student_subject_profiles(db, sid)
    return [SubjectProfileOut.model_validate(i) for i in items]


@router.get("/class/summary/{sid}")
async def class_summary(
    sid: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict:
    return await metric_service.class_summary(db, sid)


@router.get("/orientation/{sid}", response_model=OrientationReportOut)
async def orientation_report(
    sid: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_counselor_or_admin),
) -> OrientationReportOut:
    data = await metric_service.build_orientation_report(db, sid)
    if not data:
        raise HTTPException(404, detail="Étudiant introuvable")
    return OrientationReportOut(**data)
