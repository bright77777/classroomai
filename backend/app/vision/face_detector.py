"""MediaPipe FaceMesh wrapper — detects faces, returns landmarks + crops."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class FaceDetection:
    bbox: tuple[int, int, int, int]  # x, y, w, h
    landmarks: np.ndarray  # (468, 3) normalized
    landmarks_px: np.ndarray  # (468, 2) pixel coords
    face_crop: np.ndarray
    score: float = 1.0


class FaceDetector:
    """Lazy-loaded MediaPipe FaceMesh, CPU only."""

    def __init__(
        self,
        max_num_faces: int | None = None,
        min_detection_confidence: float | None = None,
        min_tracking_confidence: float | None = None,
    ):
        self.max_num_faces = max_num_faces or settings.MAX_FACES_PER_FRAME
        self.min_detection_confidence = (
            min_detection_confidence or settings.FACE_DETECTION_CONFIDENCE
        )
        self.min_tracking_confidence = (
            min_tracking_confidence or settings.FACE_TRACKING_CONFIDENCE
        )
        self._mesh = None

    def _get_mesh(self):
        if self._mesh is not None:
            return self._mesh
        import mediapipe as mp  # type: ignore

        self._mesh = mp.solutions.face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=self.max_num_faces,
            refine_landmarks=True,
            min_detection_confidence=self.min_detection_confidence,
            min_tracking_confidence=self.min_tracking_confidence,
        )
        return self._mesh

    def detect(self, frame_bgr: np.ndarray) -> list[FaceDetection]:
        if frame_bgr is None or frame_bgr.size == 0:
            return []
        try:
            import cv2  # type: ignore
            mesh = self._get_mesh()
        except ImportError:
            return []

        h, w = frame_bgr.shape[:2]
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        result = mesh.process(rgb)
        rgb.flags.writeable = True

        out: list[FaceDetection] = []
        if not result.multi_face_landmarks:
            return out

        for face_landmarks in result.multi_face_landmarks:
            pts = np.array(
                [[lm.x, lm.y, lm.z] for lm in face_landmarks.landmark],
                dtype=np.float32,
            )
            pts_px = np.column_stack(
                [
                    np.clip(pts[:, 0] * w, 0, w - 1),
                    np.clip(pts[:, 1] * h, 0, h - 1),
                ]
            ).astype(np.int32)
            x_min, y_min = pts_px.min(axis=0)
            x_max, y_max = pts_px.max(axis=0)
            # pad bbox slightly
            pad = int(0.1 * max(x_max - x_min, y_max - y_min))
            x = max(0, x_min - pad)
            y = max(0, y_min - pad)
            ww = min(w - x, (x_max - x_min) + 2 * pad)
            hh = min(h - y, (y_max - y_min) + 2 * pad)
            crop = frame_bgr[y : y + hh, x : x + ww].copy()
            out.append(
                FaceDetection(
                    bbox=(int(x), int(y), int(ww), int(hh)),
                    landmarks=pts,
                    landmarks_px=pts_px,
                    face_crop=crop,
                )
            )
        return out

    def close(self) -> None:
        if self._mesh is not None:
            try:
                self._mesh.close()
            except Exception:
                pass
            self._mesh = None
