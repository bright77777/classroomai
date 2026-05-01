"""Vision pipeline unit tests — no external services needed."""
import numpy as np
import pytest

from app.vision.engagement_calculator import EngagementCalculator
from app.vision.identifier import cosine_similarity
from app.vision.tracker import ByteTracker


def test_engagement_calculator_in_range():
    calc = EngagementCalculator()
    emotions = {
        "happy": 0.5, "sad": 0.05, "angry": 0.05, "neutral": 0.3,
        "surprise": 0.05, "fear": 0.0, "disgust": 0.0, "confusion": 0.05,
    }
    s = calc.compute(
        track_id=1,
        yaw=10.0, pitch=5.0, eye_openness=0.8, gaze_on_board=True,
        emotions=emotions,
        blink_rate=15.0,
        out_of_frame_ratio=0.0,
        hand_to_face_ratio=0.0,
        posture_stability=0.9,
    )
    assert 0.0 <= s.attention_score <= 1.0
    assert 0.0 <= s.distraction_index <= 1.0
    assert 0.0 <= s.fatigue_estimate <= 1.0
    assert 0.0 <= s.frustration_score <= 1.0
    assert -1.0 <= s.engagement_index <= 1.0


def test_engagement_extreme_inattentive():
    calc = EngagementCalculator()
    emotions = {
        "happy": 0.0, "sad": 0.0, "angry": 0.5, "neutral": 0.0,
        "surprise": 0.0, "fear": 0.0, "disgust": 0.3, "confusion": 0.2,
    }
    s = calc.compute(
        track_id=2,
        yaw=80.0, pitch=50.0, eye_openness=0.1, gaze_on_board=False,
        emotions=emotions,
        blink_rate=30.0,
        out_of_frame_ratio=0.8,
        hand_to_face_ratio=0.5,
        posture_stability=0.1,
    )
    # Engagement should be clearly negative
    assert s.engagement_index < 0.0
    assert s.fatigue_estimate > 0.4
    assert s.distraction_index > 0.4


def test_cosine_similarity_identity():
    a = np.random.rand(512).astype(np.float32)
    assert pytest.approx(cosine_similarity(a, a), rel=1e-3) == 1.0


def test_cosine_similarity_orthogonal():
    a = np.zeros(512, dtype=np.float32); a[0] = 1.0
    b = np.zeros(512, dtype=np.float32); b[1] = 1.0
    assert abs(cosine_similarity(a, b)) < 1e-6


def test_tracker_basic():
    t = ByteTracker(min_hits_to_confirm=2)
    # frame 1: one detection
    out1 = t.update([(10, 10, 50, 50)])
    assert len(out1) == 1
    assert not out1[0]["is_confirmed"]
    # frame 2: same detection slightly moved → same track id
    out2 = t.update([(12, 11, 50, 50)])
    assert len(out2) == 1
    assert out2[0]["track_id"] == out1[0]["track_id"]
    assert out2[0]["is_confirmed"]


def test_tracker_expires_stale():
    t = ByteTracker(max_age_frames=2)
    t.update([(10, 10, 50, 50)])
    for _ in range(5):
        t.update([])
    # next detection should get a new track id
    out = t.update([(10, 10, 50, 50)])
    assert out[0]["track_id"] >= 2


def test_face_detector_empty_input():
    """Passing an empty array should not crash and returns []."""
    from app.vision.face_detector import FaceDetector

    d = FaceDetector()
    assert d.detect(np.zeros((0, 0, 3), dtype=np.uint8)) == []


def test_emotion_analyzer_zero_emotions_normalized():
    from app.vision.emotion_analyzer import EMOTION_KEYS, EmotionAnalyzer

    e = EmotionAnalyzer()
    # Empty input → fallback dict with neutral=0
    out = e.analyze(np.zeros((0, 0, 3), dtype=np.uint8))
    assert set(out.keys()) == set(EMOTION_KEYS)


def test_aggregator_interest_score_bounds():
    from app.vision.aggregator import interest_score

    assert 0.0 <= interest_score(1.0, 1.0, 0.0) <= 100.0
    assert 0.0 <= interest_score(-1.0, 0.0, 1.0) <= 100.0
    assert 0.0 <= interest_score(0.5, 0.5, 0.5) <= 100.0
