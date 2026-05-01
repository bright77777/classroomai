"""Student router."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.schemas.student import (
    EmbeddingStatus,
    StudentCreate,
    StudentOut,
    StudentUpdate,
)
from app.services import student_service
from app.utils.rbac import require_teacher_or_admin

router = APIRouter(prefix="/students", tags=["students"])


def _to_out(student) -> StudentOut:
    out = StudentOut.model_validate(student)
    out.has_embedding = student.embedding_vector is not None
    return out


@router.get("/", response_model=list[StudentOut])
async def list_students(
    class_group: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_teacher_or_admin),
) -> list[StudentOut]:
    items = await student_service.list_students(db, class_group)
    return [_to_out(s) for s in items]


@router.post("/", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
async def create_student(
    payload: StudentCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_teacher_or_admin),
) -> StudentOut:
    s = await student_service.create_student(db, payload)
    return _to_out(s)


@router.get("/{sid}", response_model=StudentOut)
async def get_student(
    sid: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_teacher_or_admin),
) -> StudentOut:
    s = await student_service.get_student(db, sid)
    if not s:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Étudiant introuvable")
    return _to_out(s)


@router.put("/{sid}", response_model=StudentOut)
async def update_student(
    sid: uuid.UUID,
    payload: StudentUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_teacher_or_admin),
) -> StudentOut:
    s = await student_service.get_student(db, sid)
    if not s:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Étudiant introuvable")
    s = await student_service.update_student(db, s, payload)
    return _to_out(s)


@router.post("/{sid}/enroll", response_model=StudentOut)
async def enroll_image(
    sid: uuid.UUID,
    image: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_teacher_or_admin),
) -> StudentOut:
    s = await student_service.get_student(db, sid)
    if not s:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Étudiant introuvable")
    data = await image.read()
    try:
        s = await student_service.add_enrollment_image(db, s, data)
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    return _to_out(s)


@router.get("/{sid}/embedding-status", response_model=EmbeddingStatus)
async def embedding_status(
    sid: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_teacher_or_admin),
) -> EmbeddingStatus:
    s = await student_service.get_student(db, sid)
    if not s:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Étudiant introuvable")
    return EmbeddingStatus(
        images_count=s.enrollment_images_count or 0,
        is_ready=(s.enrollment_images_count or 0) >= 3
        and s.embedding_vector is not None,
    )


@router.delete("/{sid}/embedding", response_model=StudentOut)
async def reset_embedding(
    sid: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_teacher_or_admin),
) -> StudentOut:
    s = await student_service.get_student(db, sid)
    if not s:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Étudiant introuvable")
    s = await student_service.reset_embedding(db, s)
    return _to_out(s)
