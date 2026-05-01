"""Metrics ORM models: 30s rolling, session summary, subject profile."""
import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Metric30s(Base):
    __tablename__ = "metrics_30s"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("class_sessions.id"), nullable=False
    )
    student_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("students.id"), nullable=True
    )
    anonymous_track_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    camera_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cameras.id"), nullable=False
    )
    window_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    window_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    attention_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    emotion_happy: Mapped[float | None] = mapped_column(Float, nullable=True)
    emotion_sad: Mapped[float | None] = mapped_column(Float, nullable=True)
    emotion_angry: Mapped[float | None] = mapped_column(Float, nullable=True)
    emotion_neutral: Mapped[float | None] = mapped_column(Float, nullable=True)
    emotion_surprise: Mapped[float | None] = mapped_column(Float, nullable=True)
    emotion_fear: Mapped[float | None] = mapped_column(Float, nullable=True)
    emotion_disgust: Mapped[float | None] = mapped_column(Float, nullable=True)
    emotion_confusion: Mapped[float | None] = mapped_column(Float, nullable=True)

    blink_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    head_yaw: Mapped[float | None] = mapped_column(Float, nullable=True)
    head_pitch: Mapped[float | None] = mapped_column(Float, nullable=True)
    head_roll: Mapped[float | None] = mapped_column(Float, nullable=True)
    eye_openness: Mapped[float | None] = mapped_column(Float, nullable=True)
    gaze_on_board: Mapped[float | None] = mapped_column(Float, nullable=True)
    posture_stability: Mapped[float | None] = mapped_column(Float, nullable=True)
    hand_to_face_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    out_of_frame_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)

    engagement_index: Mapped[float | None] = mapped_column(Float, nullable=True)
    distraction_index: Mapped[float | None] = mapped_column(Float, nullable=True)
    fatigue_estimate: Mapped[float | None] = mapped_column(Float, nullable=True)
    reactivity_index: Mapped[float | None] = mapped_column(Float, nullable=True)

    frames_analyzed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        Index("ix_metrics30s_session_window", "session_id", "window_start"),
        Index("ix_metrics30s_student_window", "student_id", "window_start"),
    )


class SessionSummary(Base):
    __tablename__ = "session_summaries"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("class_sessions.id"), nullable=False
    )
    student_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("students.id"), nullable=True
    )
    avg_attention: Mapped[float | None] = mapped_column(Float, nullable=True)
    avg_engagement: Mapped[float | None] = mapped_column(Float, nullable=True)
    avg_fatigue: Mapped[float | None] = mapped_column(Float, nullable=True)
    dominant_emotion: Mapped[str | None] = mapped_column(String(50), nullable=True)
    peak_attention_timestamp: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    lowest_engagement_timestamp: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    total_out_of_frame_seconds: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )
    confusion_peaks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("session_id", "student_id", name="uq_session_student_summary"),
    )


class SubjectProfile(Base):
    __tablename__ = "subject_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("students.id"), nullable=False
    )
    subject: Mapped[str] = mapped_column(String(100), nullable=False)
    avg_engagement: Mapped[float | None] = mapped_column(Float, nullable=True)
    avg_attention: Mapped[float | None] = mapped_column(Float, nullable=True)
    avg_fatigue: Mapped[float | None] = mapped_column(Float, nullable=True)
    sessions_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    interest_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("student_id", "subject", name="uq_student_subject"),
    )
