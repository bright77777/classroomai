"""Initial schema — users, cameras, students, sessions, metrics, summaries, profiles, alerts.

Revision ID: 0001_initial
Revises:
Create Date: 2026-04-28
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from pgvector.sqlalchemy import Vector

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    user_role = postgresql.ENUM(
        "admin", "enseignant", "conseiller_orientation", "psychologue",
        name="user_role_enum",
    )
    user_role.create(op.get_bind(), checkfirst=True)

    session_status = postgresql.ENUM(
        "active", "paused", "completed", name="session_status_enum"
    )
    session_status.create(op.get_bind(), checkfirst=True)

    alert_type = postgresql.ENUM(
        "FATIGUE_ELEVEE",
        "DETRESSE_POSSIBLE",
        "DISTRACTION_PROLONGEE",
        "ABSENCE_PROLONGEE",
        "CONFUSION_COLLECTIVE",
        name="alert_type_enum",
    )
    alert_type.create(op.get_bind(), checkfirst=True)

    alert_severity = postgresql.ENUM(
        "info", "warning", "critical", name="alert_severity_enum"
    )
    alert_severity.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column(
            "role",
            postgresql.ENUM(name="user_role_enum", create_type=False),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "cameras",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("stream_url", sa.String(500), nullable=False),
        sa.Column("username", sa.String(100), nullable=True),
        sa.Column("password_encrypted", sa.String(500), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("fps_target", sa.Integer(), nullable=False, server_default="4"),
        sa.Column("resolution_width", sa.Integer(), nullable=False, server_default="1280"),
        sa.Column("resolution_height", sa.Integer(), nullable=False, server_default="720"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_table(
        "students",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("first_name", sa.String(100), nullable=False),
        sa.Column("last_name", sa.String(100), nullable=False),
        sa.Column("student_code", sa.String(50), nullable=False, unique=True),
        sa.Column("class_group", sa.String(50), nullable=True),
        sa.Column("embedding_vector", Vector(512), nullable=True),
        sa.Column(
            "enrollment_images_count", sa.Integer(), nullable=False, server_default="0"
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_students_code", "students", ["student_code"], unique=True)

    op.create_table(
        "class_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("subject", sa.String(100), nullable=False),
        sa.Column(
            "teacher_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column(
            "camera_ids",
            postgresql.ARRAY(postgresql.UUID(as_uuid=True)),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "status",
            postgresql.ENUM(name="session_status_enum", create_type=False),
            nullable=False,
            server_default="active",
        ),
        sa.Column("notes", sa.Text(), nullable=True),
    )
    op.create_index("ix_sessions_teacher", "class_sessions", ["teacher_id"])

    op.create_table(
        "metrics_30s",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("class_sessions.id"),
            nullable=False,
        ),
        sa.Column(
            "student_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("students.id"),
            nullable=True,
        ),
        sa.Column("anonymous_track_id", sa.String(50), nullable=True),
        sa.Column(
            "camera_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("cameras.id"),
            nullable=False,
        ),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("window_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attention_score", sa.Float(), nullable=True),
        sa.Column("emotion_happy", sa.Float(), nullable=True),
        sa.Column("emotion_sad", sa.Float(), nullable=True),
        sa.Column("emotion_angry", sa.Float(), nullable=True),
        sa.Column("emotion_neutral", sa.Float(), nullable=True),
        sa.Column("emotion_surprise", sa.Float(), nullable=True),
        sa.Column("emotion_fear", sa.Float(), nullable=True),
        sa.Column("emotion_disgust", sa.Float(), nullable=True),
        sa.Column("emotion_confusion", sa.Float(), nullable=True),
        sa.Column("blink_rate", sa.Float(), nullable=True),
        sa.Column("head_yaw", sa.Float(), nullable=True),
        sa.Column("head_pitch", sa.Float(), nullable=True),
        sa.Column("head_roll", sa.Float(), nullable=True),
        sa.Column("eye_openness", sa.Float(), nullable=True),
        sa.Column("gaze_on_board", sa.Float(), nullable=True),
        sa.Column("posture_stability", sa.Float(), nullable=True),
        sa.Column("hand_to_face_ratio", sa.Float(), nullable=True),
        sa.Column("out_of_frame_ratio", sa.Float(), nullable=True),
        sa.Column("engagement_index", sa.Float(), nullable=True),
        sa.Column("distraction_index", sa.Float(), nullable=True),
        sa.Column("fatigue_estimate", sa.Float(), nullable=True),
        sa.Column("reactivity_index", sa.Float(), nullable=True),
        sa.Column("frames_analyzed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index(
        "ix_metrics30s_session_window", "metrics_30s", ["session_id", "window_start"]
    )
    op.create_index(
        "ix_metrics30s_student_window", "metrics_30s", ["student_id", "window_start"]
    )

    op.create_table(
        "session_summaries",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("class_sessions.id"),
            nullable=False,
        ),
        sa.Column(
            "student_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("students.id"),
            nullable=True,
        ),
        sa.Column("avg_attention", sa.Float(), nullable=True),
        sa.Column("avg_engagement", sa.Float(), nullable=True),
        sa.Column("avg_fatigue", sa.Float(), nullable=True),
        sa.Column("dominant_emotion", sa.String(50), nullable=True),
        sa.Column("peak_attention_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "lowest_engagement_timestamp", sa.DateTime(timezone=True), nullable=True
        ),
        sa.Column("total_out_of_frame_seconds", sa.Float(), nullable=True),
        sa.Column("confusion_peaks", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint(
            "session_id", "student_id", name="uq_session_student_summary"
        ),
    )

    op.create_table(
        "subject_profiles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "student_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("students.id"),
            nullable=False,
        ),
        sa.Column("subject", sa.String(100), nullable=False),
        sa.Column("avg_engagement", sa.Float(), nullable=True),
        sa.Column("avg_attention", sa.Float(), nullable=True),
        sa.Column("avg_fatigue", sa.Float(), nullable=True),
        sa.Column("sessions_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("interest_score", sa.Float(), nullable=True),
        sa.Column(
            "last_updated",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("student_id", "subject", name="uq_student_subject"),
    )

    op.create_table(
        "alerts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "student_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("students.id"),
            nullable=True,
        ),
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("class_sessions.id"),
            nullable=False,
        ),
        sa.Column(
            "alert_type",
            postgresql.ENUM(name="alert_type_enum", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "severity",
            postgresql.ENUM(name="alert_severity_enum", create_type=False),
            nullable=False,
        ),
        sa.Column("message_fr", sa.Text(), nullable=False),
        sa.Column(
            "triggered_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "acknowledged_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
    )
    op.create_index("ix_alerts_session", "alerts", ["session_id"])
    op.create_index("ix_alerts_student", "alerts", ["student_id"])


def downgrade() -> None:
    op.drop_table("alerts")
    op.drop_table("subject_profiles")
    op.drop_table("session_summaries")
    op.drop_table("metrics_30s")
    op.drop_table("class_sessions")
    op.drop_table("students")
    op.drop_table("cameras")
    op.drop_table("users")
    op.execute("DROP TYPE IF EXISTS alert_severity_enum")
    op.execute("DROP TYPE IF EXISTS alert_type_enum")
    op.execute("DROP TYPE IF EXISTS session_status_enum")
    op.execute("DROP TYPE IF EXISTS user_role_enum")
