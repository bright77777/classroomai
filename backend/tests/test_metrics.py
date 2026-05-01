"""Tests for metric aggregation logic (no DB)."""
import pytest

from app.vision.aggregator import interest_score


def test_interest_score_examples():
    # high engagement, high attention, low fatigue → high interest
    s_high = interest_score(0.9, 0.9, 0.1)
    s_low = interest_score(-0.5, 0.1, 0.9)
    assert s_high > s_low
    assert 0.0 <= s_high <= 100.0
    assert 0.0 <= s_low <= 100.0


def test_engagement_calculator_emotion_weights():
    from app.vision.engagement_calculator import EngagementCalculator

    calc = EngagementCalculator()
    happy_dom = {"happy": 1.0, "neutral": 0.0, "sad": 0, "angry": 0,
                 "surprise": 0, "fear": 0, "disgust": 0, "confusion": 0}
    angry_dom = {"happy": 0.0, "neutral": 0.0, "sad": 0, "angry": 1.0,
                 "surprise": 0, "fear": 0, "disgust": 0, "confusion": 0}

    s_happy = calc.compute(1, yaw=0, pitch=0, eye_openness=0.9, gaze_on_board=True,
                           emotions=happy_dom, blink_rate=15,
                           out_of_frame_ratio=0, hand_to_face_ratio=0,
                           posture_stability=1.0)
    s_angry = calc.compute(2, yaw=0, pitch=0, eye_openness=0.9, gaze_on_board=True,
                           emotions=angry_dom, blink_rate=15,
                           out_of_frame_ratio=0, hand_to_face_ratio=0,
                           posture_stability=1.0)
    assert s_happy.engagement_index > s_angry.engagement_index


def test_clamp_engagement_bounds():
    from app.vision.engagement_calculator import EngagementCalculator

    calc = EngagementCalculator()
    e = calc.compute(
        1, yaw=180, pitch=120, eye_openness=2.0, gaze_on_board=True,
        emotions={k: 0.0 for k in (
            "happy","sad","angry","neutral","surprise","fear","disgust","confusion"
        )} | {"neutral": 1.0},
        blink_rate=200,
        out_of_frame_ratio=2.0, hand_to_face_ratio=2.0,
        posture_stability=-1.0,
    )
    # Engagement allowed -1..1, all others 0..1
    assert -1.0 <= e.engagement_index <= 1.0
    assert 0.0 <= e.attention_score <= 1.0
    assert 0.0 <= e.fatigue_estimate <= 1.0
    assert 0.0 <= e.distraction_index <= 1.0
