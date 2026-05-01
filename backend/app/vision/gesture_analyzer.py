"""Gesture analyzer: hand-to-face proximity, posture stability, out-of-frame."""
from __future__ import annotations

import logging
from collections import deque
from dataclasses import dataclass

import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class GestureResult:
    hand_to_face: bool
    posture_stability: float  # 0..1, higher = more stable
    out_of_frame: bool


class GestureAnalyzer:
    """Tracks rolling face-center history per track to compute stability."""

    def __init__(self, history_size: int = 10, oof_threshold: int = 3):
        self._history: dict[int | str, deque[tuple[float, float]]] = {}
        self._missing_count: dict[int | str, int] = {}
        self.history_size = history_size
        self.oof_threshold = oof_threshold
        self._hands = None

    def _get_hands(self):
        if self._hands is not None:
            return self._hands
        try:
            import mediapipe as mp  # type: ignore

            self._hands = mp.solutions.hands.Hands(
                static_image_mode=False,
                max_num_hands=2,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5,
            )
        except ImportError:
            return None
        return self._hands

    def detect_hands(self, frame_bgr: np.ndarray) -> list[np.ndarray]:
        """Returns a list of (21, 2) pixel-space hand landmark arrays."""
        hands = self._get_hands()
        if hands is None or frame_bgr is None or frame_bgr.size == 0:
            return []
        try:
            import cv2  # type: ignore
        except ImportError:
            return []
        h, w = frame_bgr.shape[:2]
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        result = hands.process(rgb)
        out: list[np.ndarray] = []
        if not getattr(result, "multi_hand_landmarks", None):
            return out
        for hl in result.multi_hand_landmarks:
            pts = np.array(
                [[lm.x * w, lm.y * h] for lm in hl.landmark], dtype=np.float32
            )
            out.append(pts)
        return out

    def analyze(
        self,
        track_id: int | str,
        face_bbox: tuple[int, int, int, int] | None,
        hand_landmarks_list: list[np.ndarray],
        face_present: bool,
    ) -> GestureResult:
        # out-of-frame tracking
        if not face_present:
            self._missing_count[track_id] = self._missing_count.get(track_id, 0) + 1
            out_of_frame = self._missing_count[track_id] >= self.oof_threshold
            return GestureResult(False, 0.5, out_of_frame)
        else:
            self._missing_count[track_id] = 0

        # posture stability — std of face center over last N frames
        if face_bbox is not None:
            x, y, w, h = face_bbox
            cx, cy = x + w / 2.0, y + h / 2.0
            hist = self._history.setdefault(
                track_id, deque(maxlen=self.history_size)
            )
            hist.append((cx, cy))
            if len(hist) >= 3:
                arr = np.array(hist, dtype=np.float32)
                std = float(np.linalg.norm(arr.std(axis=0)))
                # normalize (50 px std == fully unstable)
                stability = max(0.0, 1.0 - min(std / 50.0, 1.0))
            else:
                stability = 1.0
        else:
            stability = 0.5

        # hand-to-face: any landmark within 50px of face bbox
        hand_to_face = False
        if face_bbox is not None and hand_landmarks_list:
            x, y, w, h = face_bbox
            margin = 50
            for hl in hand_landmarks_list:
                if hl.size == 0:
                    continue
                inside_x = (hl[:, 0] >= x - margin) & (hl[:, 0] <= x + w + margin)
                inside_y = (hl[:, 1] >= y - margin) & (hl[:, 1] <= y + h + margin)
                if np.any(inside_x & inside_y):
                    hand_to_face = True
                    break

        return GestureResult(
            hand_to_face=hand_to_face,
            posture_stability=stability,
            out_of_frame=False,
        )

    def cleanup_track(self, track_id: int | str) -> None:
        self._history.pop(track_id, None)
        self._missing_count.pop(track_id, None)
