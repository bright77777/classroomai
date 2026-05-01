"""Metric schemas."""
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class Metric30sOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    student_id: uuid.UUID | None
    anonymous_track_id: str | None
    camera_id: uuid.UUID
    window_start: datetime
    window_end: datetime
    attention_score: float | None
    emotion_happy: float | None
    emotion_sad: float | None
    emotion_angry: float | None
    emotion_neutral: float | None
    emotion_surprise: float | None
    emotion_fear: float | None
    emotion_disgust: float | None
    emotion_confusion: float | None
    blink_rate: float | None
    head_yaw: float | None
    head_pitch: float | None
    head_roll: float | None
    eye_openness: float | None
    gaze_on_board: float | None
    posture_stability: float | None
    hand_to_face_ratio: float | None
    out_of_frame_ratio: float | None
    engagement_index: float | None
    distraction_index: float | None
    fatigue_estimate: float | None
    reactivity_index: float | None
    frames_analyzed: int


class SessionSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    student_id: uuid.UUID | None
    avg_attention: float | None
    avg_engagement: float | None
    avg_fatigue: float | None
    dominant_emotion: str | None
    peak_attention_timestamp: datetime | None
    lowest_engagement_timestamp: datetime | None
    total_out_of_frame_seconds: float | None
    confusion_peaks: int


class SubjectProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    student_id: uuid.UUID
    subject: str
    avg_engagement: float | None
    avg_attention: float | None
    avg_fatigue: float | None
    sessions_count: int
    interest_score: float | None
    last_updated: datetime


class StudentMetricFrame(BaseModel):
    student_id: str | None  # may be "anon_*"
    track_id: int | str
    bbox: list[float]  # [x, y, w, h]
    engagement_index: float
    attention_score: float
    fatigue_estimate: float
    distraction_index: float
    emotion_distribution: dict[str, float]
    head_pose: dict[str, float]
    eye_openness: float
    gaze_on_board: float
    posture_stability: float
    timestamp: datetime
    display_name: str | None = None


class ClassSummary(BaseModel):
    avg_engagement: float
    avg_attention: float
    pct_attentive: float
    pct_distracted: float
    pct_confused: float
    students_count: int


class TimelinePoint(BaseModel):
    timestamp: datetime
    avg_engagement: float
    avg_attention: float
    dominant_emotion: str | None


class OrientationReportOut(BaseModel):
    student_id: uuid.UUID
    student_name: str
    class_group: str | None
    subject_profiles: list[SubjectProfileOut]
    top_subjects: list[str]
    bottom_subjects: list[str]
    narrative_fr: str
    trends: dict[str, list[dict]]
