"""Face identifier — FaceNet (vggface2) embeddings + cosine similarity to enrolled students."""
from __future__ import annotations

import logging
import threading
import uuid
from dataclasses import dataclass
from typing import Optional

import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import AsyncSessionLocal
from app.models.student import Student

logger = logging.getLogger(__name__)


@dataclass
class IdentifierResult:
    student_id: Optional[uuid.UUID]
    similarity: float
    anonymous_id: Optional[str]


class FaceIdentifier:
    """Singleton-ish wrapper around FaceNet (CPU)."""

    def __init__(self):
        self._model = None
        self._lock = threading.Lock()
        self._embeddings: dict[uuid.UUID, np.ndarray] = {}
        self._embeddings_loaded = False

    def _get_model(self):
        if self._model is not None:
            return self._model
        with self._lock:
            if self._model is not None:
                return self._model
            try:
                import torch  # type: ignore
                from facenet_pytorch import InceptionResnetV1  # type: ignore

                model = InceptionResnetV1(pretrained="vggface2").eval()
                # CPU only
                model = model.to("cpu")
                self._model = model
            except ImportError:
                logger.error("facenet-pytorch not available")
                return None
        return self._model

    def extract_embedding(self, face_crop_bgr: np.ndarray) -> Optional[np.ndarray]:
        if face_crop_bgr is None or face_crop_bgr.size == 0:
            return None
        model = self._get_model()
        if model is None:
            return None
        try:
            import cv2  # type: ignore
            import torch  # type: ignore
        except ImportError:
            return None

        face = cv2.resize(face_crop_bgr, (160, 160))
        face = cv2.cvtColor(face, cv2.COLOR_BGR2RGB).astype(np.float32)
        face = (face - 127.5) / 128.0
        tensor = torch.from_numpy(face).permute(2, 0, 1).unsqueeze(0)
        with torch.no_grad():
            emb = model(tensor).cpu().numpy()[0]
        # L2-normalize
        norm = np.linalg.norm(emb)
        if norm > 0:
            emb = emb / norm
        return emb.astype(np.float32)

    async def load_embeddings(self, db: AsyncSession | None = None) -> None:
        async def _do(_db: AsyncSession):
            result = await _db.execute(
                select(Student.id, Student.embedding_vector).where(
                    Student.embedding_vector.isnot(None)
                )
            )
            new_cache: dict[uuid.UUID, np.ndarray] = {}
            for sid, vec in result.all():
                if vec is None:
                    continue
                arr = np.asarray(vec, dtype=np.float32)
                norm = np.linalg.norm(arr)
                if norm > 0:
                    arr = arr / norm
                new_cache[sid] = arr
            with self._lock:
                self._embeddings = new_cache
                self._embeddings_loaded = True

        if db is not None:
            await _do(db)
        else:
            async with AsyncSessionLocal() as _db:
                await _do(_db)

    def identify(
        self, embedding: np.ndarray, track_id: int | str
    ) -> IdentifierResult:
        if embedding is None or not self._embeddings:
            return IdentifierResult(
                student_id=None,
                similarity=0.0,
                anonymous_id=f"anon_{track_id}",
            )

        best_id = None
        best_sim = -1.0
        with self._lock:
            for sid, ref in self._embeddings.items():
                sim = float(np.dot(embedding, ref))
                if sim > best_sim:
                    best_sim = sim
                    best_id = sid

        if best_sim >= settings.EMBEDDING_SIMILARITY_THRESHOLD and best_id is not None:
            return IdentifierResult(
                student_id=best_id, similarity=best_sim, anonymous_id=None
            )
        return IdentifierResult(
            student_id=None,
            similarity=best_sim,
            anonymous_id=f"anon_{track_id}",
        )

    def update_student(self, student_id: uuid.UUID, embedding: np.ndarray) -> None:
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = embedding / norm
        with self._lock:
            self._embeddings[student_id] = embedding.astype(np.float32)

    def remove_student(self, student_id: uuid.UUID) -> None:
        with self._lock:
            self._embeddings.pop(student_id, None)


face_identifier = FaceIdentifier()


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Free helper used by tests."""
    a = np.asarray(a, dtype=np.float32)
    b = np.asarray(b, dtype=np.float32)
    na = np.linalg.norm(a)
    nb = np.linalg.norm(b)
    if na == 0 or nb == 0:
        return 0.0
    return float(np.dot(a, b) / (na * nb))
