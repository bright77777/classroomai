"""Head pose + gaze analysis from MediaPipe FaceMesh landmarks (CPU)."""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass
from typing import Optional

import numpy as np

# 6-point 3D reference model (in arbitrary mm units)
MODEL_3D = np.array(
    [
        (0.0, 0.0, 0.0),          # nose tip       (1)
        (0.0, -63.6, -12.5),      # chin           (152)
        (-43.3, 32.7, -26.0),     # left eye corner (263)  (mirrored from right)
        (43.3, 32.7, -26.0),      # right eye corner (33)
        (-28.9, -28.9, -24.1),    # left mouth corner (287)
        (28.9, -28.9, -24.1),     # right mouth corner (57)
    ],
    dtype=np.float64,
)
LANDMARK_INDICES = (1, 152, 263, 33, 287, 57)

# Eye openness landmarks (MediaPipe FaceMesh)
LEFT_EYE_TOP, LEFT_EYE_BOTTOM = 159, 145
LEFT_EYE_LEFT, LEFT_EYE_RIGHT = 33, 133
RIGHT_EYE_TOP, RIGHT_EYE_BOTTOM = 386, 374
RIGHT_EYE_LEFT, RIGHT_EYE_RIGHT = 362, 263


@dataclass
class GazeResult:
    yaw: float
    pitch: float
    roll: float
    eye_openness: float
    gaze_on_board: bool
    blink: bool


class GazeAnalyzer:
    """Per-track stateful analyzer (keeps blink history)."""

    def __init__(self, history_size: int = 10):
        self._eye_history: dict[int | str, deque[float]] = {}
        self.history_size = history_size

    def _get_history(self, track_id: int | str) -> deque[float]:
        if track_id not in self._eye_history:
            self._eye_history[track_id] = deque(maxlen=self.history_size)
        return self._eye_history[track_id]

    def analyze(
        self,
        landmarks_px: np.ndarray,
        frame_shape: tuple[int, int],
        track_id: int | str,
    ) -> GazeResult:
        if landmarks_px is None or len(landmarks_px) < 468:
            return GazeResult(0.0, 0.0, 0.0, 1.0, False, False)
        h, w = frame_shape[:2]

        image_pts = np.array(
            [landmarks_px[i] for i in LANDMARK_INDICES],
            dtype=np.float64,
        )

        focal_length = float(w)
        center = (w / 2.0, h / 2.0)
        camera_matrix = np.array(
            [[focal_length, 0, center[0]],
             [0, focal_length, center[1]],
             [0, 0, 1]],
            dtype=np.float64,
        )
        dist_coeffs = np.zeros((4, 1), dtype=np.float64)

        yaw = pitch = roll = 0.0
        try:
            import cv2  # type: ignore

            ok, rvec, tvec = cv2.solvePnP(
                MODEL_3D, image_pts, camera_matrix, dist_coeffs,
                flags=cv2.SOLVEPNP_ITERATIVE,
            )
            if ok:
                rot_mat, _ = cv2.Rodrigues(rvec)
                # Decompose rotation matrix to euler angles (yaw, pitch, roll)
                sy = math.sqrt(rot_mat[0, 0] ** 2 + rot_mat[1, 0] ** 2)
                singular = sy < 1e-6
                if not singular:
                    pitch = math.degrees(math.atan2(rot_mat[2, 1], rot_mat[2, 2]))
                    yaw = math.degrees(math.atan2(-rot_mat[2, 0], sy))
                    roll = math.degrees(math.atan2(rot_mat[1, 0], rot_mat[0, 0]))
                else:
                    pitch = math.degrees(math.atan2(-rot_mat[1, 2], rot_mat[1, 1]))
                    yaw = math.degrees(math.atan2(-rot_mat[2, 0], sy))
                    roll = 0.0
        except Exception:
            pass

        # Eye openness as average of (vertical / horizontal) for both eyes
        def _open(top, bot, left, right) -> float:
            vy = float(np.linalg.norm(landmarks_px[top] - landmarks_px[bot]))
            hx = float(np.linalg.norm(landmarks_px[left] - landmarks_px[right]))
            return vy / hx if hx > 0 else 0.0

        left_open = _open(LEFT_EYE_TOP, LEFT_EYE_BOTTOM, LEFT_EYE_LEFT, LEFT_EYE_RIGHT)
        right_open = _open(RIGHT_EYE_TOP, RIGHT_EYE_BOTTOM, RIGHT_EYE_LEFT, RIGHT_EYE_RIGHT)
        eye_openness = max(0.0, min(1.0, (left_open + right_open) / 2.0 / 0.4))

        history = self._get_history(track_id)
        history.append(eye_openness)
        # Blink = closed for >=2 consecutive frames
        blink = (
            len(history) >= 2
            and history[-1] < 0.2
            and history[-2] < 0.2
        )

        gaze_on_board = abs(yaw) < 25.0 and abs(pitch) < 20.0

        return GazeResult(
            yaw=yaw,
            pitch=pitch,
            roll=roll,
            eye_openness=eye_openness,
            gaze_on_board=gaze_on_board,
            blink=blink,
        )

    def cleanup_track(self, track_id: int | str) -> None:
        self._eye_history.pop(track_id, None)
