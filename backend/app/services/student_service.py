"""Student service: CRUD + enrollment (face embedding extraction)."""
from __future__ import annotations

import io
import uuid
from typing import Optional

import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.student import Student
from app.schemas.student import StudentCreate, StudentUpdate


async def list_students(
    db: AsyncSession, class_group: Optional[str] = None
) -> list[Student]:
    stmt = select(Student)
    if class_group:
        stmt = stmt.where(Student.class_group == class_group)
    stmt = stmt.order_by(Student.last_name, Student.first_name)
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def get_student(db: AsyncSession, student_id: uuid.UUID) -> Student | None:
    res = await db.execute(select(Student).where(Student.id == student_id))
    return res.scalar_one_or_none()


async def create_student(db: AsyncSession, payload: StudentCreate) -> Student:
    student = Student(
        first_name=payload.first_name,
        last_name=payload.last_name,
        student_code=payload.student_code,
        class_group=payload.class_group,
    )
    db.add(student)
    await db.commit()
    await db.refresh(student)
    return student


async def update_student(
    db: AsyncSession, student: Student, payload: StudentUpdate
) -> Student:
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(student, k, v)
    await db.commit()
    await db.refresh(student)
    return student


async def add_enrollment_image(
    db: AsyncSession, student: Student, image_bytes: bytes
) -> Student:
    """Extract embedding from one image, average into the running embedding."""
    try:
        import cv2  # type: ignore
    except ImportError:
        raise RuntimeError("OpenCV non disponible pour l'enrôlement")

    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if frame is None:
        raise ValueError("Image illisible")

    # Detect face
    from app.vision.face_detector import FaceDetector
    from app.vision.identifier import face_identifier

    detector = FaceDetector(max_num_faces=1)
    faces = detector.detect(frame)
    detector.close()
    if not faces:
        raise ValueError("Aucun visage détecté dans l'image")

    emb = face_identifier.extract_embedding(faces[0].face_crop)
    if emb is None:
        raise RuntimeError("Extraction d'embedding échouée")

    n = student.enrollment_images_count or 0
    if student.embedding_vector is not None and n > 0:
        prev = np.asarray(student.embedding_vector, dtype=np.float32)
        new_vec = (prev * n + emb) / (n + 1)
    else:
        new_vec = emb

    norm = np.linalg.norm(new_vec)
    if norm > 0:
        new_vec = new_vec / norm

    student.embedding_vector = new_vec.astype(np.float32).tolist()
    student.enrollment_images_count = n + 1
    await db.commit()
    await db.refresh(student)

    # update in-memory cache
    face_identifier.update_student(student.id, np.asarray(new_vec, dtype=np.float32))
    return student


async def reset_embedding(db: AsyncSession, student: Student) -> Student:
    from app.vision.identifier import face_identifier

    student.embedding_vector = None
    student.enrollment_images_count = 0
    await db.commit()
    await db.refresh(student)
    face_identifier.remove_student(student.id)
    return student
