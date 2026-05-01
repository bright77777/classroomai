"""Engagement composite calculator. All values clamped per the master spec."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


@dataclass
class EngagementScores:
    attention_score: float
    frustration_score: float
    distraction_index: float
    engagement_index: float  # [-1, 1]
    fatigue_estimate: float
    reactivity_index: float


class EngagementCalculator:
    """Stateful per-track: keeps history of dominant emotion to compute reactivity."""

    def __init__(self, history_size: int = 5):
        self._emotion_history: dict[int | str, deque[float]] = {}
        self.history_size = history_size

    def compute(
        self,
        track_id: int | str,
        yaw: float,
        pitch: float,
        eye_openness: float,
        gaze_on_board: bool,
        emotions: dict[str, float],
        blink_rate: float,
        out_of_frame_ratio: float,
        hand_to_face_ratio: float,
        posture_stability: float,
    ) -> EngagementScores:
        # Attention score
        attention = (
            (1.0 - abs(yaw) / 90.0) * 0.35
            + (1.0 - abs(pitch) / 60.0) * 0.25
            + eye_openness * 0.25
            + (1.0 if gaze_on_board else 0.0) * 0.15
        )
        attention_score = _clamp(attention)

        # Frustration
        frustration = (
            emotions.get("angry", 0.0) * 0.4
            + emotions.get("disgust", 0.0) * 0.3
            + emotions.get("confusion", 0.0) * 0.3
        )
        frustration_score = _clamp(frustration)

        # Distraction
        distraction = (
            out_of_frame_ratio * 0.4
            + hand_to_face_ratio * 0.3
            + (1.0 - posture_stability) * 0.3
        )
        distraction_index = _clamp(distraction)

        # Neutral/happy ratio
        sum_all = sum(emotions.values()) or 0.001
        neutral_happy_ratio = (
            emotions.get("neutral", 0.0) + emotions.get("happy", 0.0)
        ) / max(sum_all, 0.001)

        engagement_index = (
            attention_score * 0.4
            + neutral_happy_ratio * 0.2
            - frustration_score * 0.2
            - distraction_index * 0.2
        )
        engagement_index = max(-1.0, min(1.0, engagement_index))

        # Fatigue
        fatigue = (
            (blink_rate / 25.0) * 0.5
            + (1.0 - eye_openness) * 0.3
            + (1.0 - posture_stability) * 0.2
        )
        fatigue_estimate = _clamp(fatigue)

        # Reactivity = std of engagement over recent windows
        hist = self._emotion_history.setdefault(
            track_id, deque(maxlen=self.history_size)
        )
        hist.append(engagement_index)
        if len(hist) >= 2:
            mean = sum(hist) / len(hist)
            var = sum((v - mean) ** 2 for v in hist) / len(hist)
            reactivity = _clamp(var ** 0.5)
        else:
            reactivity = 0.0

        return EngagementScores(
            attention_score=attention_score,
            frustration_score=frustration_score,
            distraction_index=distraction_index,
            engagement_index=engagement_index,
            fatigue_estimate=fatigue_estimate,
            reactivity_index=reactivity,
        )

    def cleanup_track(self, track_id: int | str) -> None:
        self._emotion_history.pop(track_id, None)
