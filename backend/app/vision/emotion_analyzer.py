"""Emotion analyzer — DeepFace (opencv backend, CPU). Returns 8 normalized scores."""
from __future__ import annotations

import logging
from typing import Optional

import numpy as np

logger = logging.getLogger(__name__)

EMOTION_KEYS = (
    "happy",
    "sad",
    "angry",
    "neutral",
    "surprise",
    "fear",
    "disgust",
    "confusion",
)


class EmotionAnalyzer:
    _failure_count = 0
    _success_count = 0

    def __init__(self):
        self._loaded = False

    def _ensure_loaded(self) -> bool:
        if self._loaded:
            return True
        try:
            from deepface import DeepFace  # type: ignore  # noqa
            self._loaded = True
            logger.info("EmotionAnalyzer: DeepFace import OK")
            return True
        except ImportError as exc:
            logger.error("DeepFace not installed; emotion analyzer disabled: %s", exc)
            return False

    def analyze(self, face_crop_bgr: np.ndarray) -> dict[str, float]:
        if face_crop_bgr is None or face_crop_bgr.size == 0:
            return self._zero_emotions()
        if not self._ensure_loaded():
            return self._zero_emotions()
        try:
            from deepface import DeepFace  # type: ignore

            result = DeepFace.analyze(
                img_path=face_crop_bgr,
                actions=("emotion",),
                enforce_detection=False,
                detector_backend="opencv",
                silent=True,
            )
            if isinstance(result, list):
                result = result[0] if result else {}
            raw = result.get("emotion", {}) if isinstance(result, dict) else {}
            EmotionAnalyzer._success_count += 1
            if EmotionAnalyzer._success_count <= 3 or EmotionAnalyzer._success_count % 50 == 0:
                print(
                    f"[DEEPFACE OK #{EmotionAnalyzer._success_count}] "
                    f"{ {k: round(float(v), 1) for k, v in raw.items()} if raw else 'EMPTY' }",
                    flush=True,
                )
        except Exception as exc:
            EmotionAnalyzer._failure_count += 1
            if EmotionAnalyzer._failure_count <= 5 or EmotionAnalyzer._failure_count % 50 == 0:
                print(
                    f"[DEEPFACE FAIL #{EmotionAnalyzer._failure_count}] {type(exc).__name__}: {exc}",
                    flush=True,
                )
            return self._zero_emotions()

        # DeepFace returns scores 0-100. Normalize to 0-1.
        scaled = {k: float(raw.get(k, 0.0)) / 100.0 for k in (
            "happy", "sad", "angry", "neutral", "surprise", "fear", "disgust"
        )}
        # Confusion as proxy combination
        scaled["confusion"] = (
            scaled["fear"] * 0.4 + scaled["surprise"] * 0.3 + scaled["sad"] * 0.3
        )
        # Renormalize so sum = 1.0
        total = sum(scaled.values())
        if total <= 0:
            return self._zero_emotions(neutral=1.0)
        return {k: v / total for k, v in scaled.items()}

    @staticmethod
    def _zero_emotions(neutral: float = 0.0) -> dict[str, float]:
        d = {k: 0.0 for k in EMOTION_KEYS}
        d["neutral"] = neutral
        return d
