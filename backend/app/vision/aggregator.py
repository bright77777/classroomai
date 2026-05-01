"""Aggregator: 30s rolling windows, session summary, subject profile updates."""
from __future__ import annotations

import json
import logging
import statistics
import time
import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models.metric import Metric30s, SessionSummary, SubjectProfile
from app.models.session import ClassSession

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# Per-track in-memory accumulator. Outer key is session_id, inner is track_key.
# track_key = (student_id_or_anon, camera_id)
_buffers: dict[str, dict[tuple[str, str], dict[str, list[float]]]] = defaultdict(
    lambda: defaultdict(lambda: defaultdict(list))
)
_window_starts: dict[str, datetime] = {}


def push_frame_metrics(session_id: str, camera_id: str, frame_dict: dict[str, Any]) -> None:
    """Called by pipeline.py for each analyzed frame."""
    student_key = (
        str(frame_dict.get("student_id"))
        if frame_dict.get("student_id")
        else (frame_dict.get("anonymous_id") or f"anon_{frame_dict.get('track_id')}")
    )
    key = (student_key, str(camera_id))
    buf = _buffers[session_id][key]

    # Numeric fields to track
    pose = frame_dict.get("head_pose") or {}
    emotions = frame_dict.get("emotion_distribution") or {}
    fields = {
        "attention_score": frame_dict.get("attention_score"),
        "engagement_index": frame_dict.get("engagement_index"),
        "fatigue_estimate": frame_dict.get("fatigue_estimate"),
        "distraction_index": frame_dict.get("distraction_index"),
        "eye_openness": frame_dict.get("eye_openness"),
        "gaze_on_board": float(frame_dict.get("gaze_on_board", False)),
        "posture_stability": frame_dict.get("posture_stability"),
        "hand_to_face": float(frame_dict.get("hand_to_face", False)),
        "out_of_frame": float(frame_dict.get("out_of_frame", False)),
        "blink": float(frame_dict.get("blink", False)),
        "head_yaw": pose.get("yaw"),
        "head_pitch": pose.get("pitch"),
        "head_roll": pose.get("roll"),
    }
    for k, v in fields.items():
        if v is not None:
            buf[k].append(float(v))

    for ek in (
        "happy", "sad", "angry", "neutral", "surprise", "fear", "disgust", "confusion"
    ):
        v = emotions.get(ek)
        if v is not None:
            buf[f"emotion_{ek}"].append(float(v))

    buf["frames"].append(1.0)
    if frame_dict.get("student_id"):
        buf["student_id"] = frame_dict.get("student_id")
    if frame_dict.get("anonymous_id"):
        buf["anonymous_id"] = frame_dict.get("anonymous_id")

    if session_id not in _window_starts:
        _window_starts[session_id] = _utcnow()


async def flush_window(window_seconds: int = 30) -> int:
    """Flush all session buffers older than `window_seconds`. Returns rows written."""
    now = _utcnow()
    written = 0
    sessions_to_flush = list(_buffers.keys())

    async with AsyncSessionLocal() as db:
        for sid in sessions_to_flush:
            window_start = _window_starts.get(sid)
            if window_start is None:
                _window_starts[sid] = now
                continue
            if (now - window_start).total_seconds() < window_seconds:
                continue

            session_buf = _buffers.pop(sid, {})
            _window_starts[sid] = now

            for (student_key, camera_id), fields in session_buf.items():
                frames = int(sum(fields.get("frames", [0.0])) or 0)
                if frames == 0:
                    continue

                def _avg(name: str) -> float | None:
                    vals = fields.get(name) or []
                    return float(statistics.fmean(vals)) if vals else None

                blink_count = int(sum(fields.get("blink", []) or []))
                # Convert blink count to blinks-per-minute (approx).
                # Use the actual elapsed window when window_seconds==0 (final flush at end_session).
                elapsed = (now - window_start).total_seconds() or float(window_seconds) or 1.0
                blink_rate = (blink_count / elapsed) * 60.0 if frames else 0.0

                student_id_raw = fields.get("student_id")
                if isinstance(student_id_raw, list) and student_id_raw:
                    student_id_raw = student_id_raw[0]
                if isinstance(student_id_raw, uuid.UUID):
                    student_uuid = student_id_raw
                elif isinstance(student_id_raw, str):
                    try:
                        student_uuid = uuid.UUID(student_id_raw)
                    except (ValueError, TypeError):
                        student_uuid = None
                else:
                    student_uuid = None

                anon_track = fields.get("anonymous_id")
                if isinstance(anon_track, list) and anon_track:
                    anon_track = anon_track[0]
                if not isinstance(anon_track, str):
                    anon_track = None
                if student_uuid is None and anon_track is None and student_key.startswith("anon_"):
                    anon_track = student_key

                try:
                    cam_uuid = uuid.UUID(camera_id)
                    sess_uuid = uuid.UUID(sid)
                except (ValueError, TypeError):
                    continue

                row = Metric30s(
                    session_id=sess_uuid,
                    student_id=student_uuid,
                    anonymous_track_id=anon_track,
                    camera_id=cam_uuid,
                    window_start=window_start,
                    window_end=now,
                    attention_score=_avg("attention_score"),
                    emotion_happy=_avg("emotion_happy"),
                    emotion_sad=_avg("emotion_sad"),
                    emotion_angry=_avg("emotion_angry"),
                    emotion_neutral=_avg("emotion_neutral"),
                    emotion_surprise=_avg("emotion_surprise"),
                    emotion_fear=_avg("emotion_fear"),
                    emotion_disgust=_avg("emotion_disgust"),
                    emotion_confusion=_avg("emotion_confusion"),
                    blink_rate=blink_rate,
                    head_yaw=_avg("head_yaw"),
                    head_pitch=_avg("head_pitch"),
                    head_roll=_avg("head_roll"),
                    eye_openness=_avg("eye_openness"),
                    gaze_on_board=_avg("gaze_on_board"),
                    posture_stability=_avg("posture_stability"),
                    hand_to_face_ratio=_avg("hand_to_face"),
                    out_of_frame_ratio=_avg("out_of_frame"),
                    engagement_index=_avg("engagement_index"),
                    distraction_index=_avg("distraction_index"),
                    fatigue_estimate=_avg("fatigue_estimate"),
                    reactivity_index=None,
                    frames_analyzed=frames,
                )
                db.add(row)
                written += 1

        await db.commit()
    return written


async def compute_session_summary(session_id: uuid.UUID) -> int:
    """Aggregate per-student summaries when a session ends."""
    written = 0
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Metric30s).where(Metric30s.session_id == session_id)
        )
        rows = result.scalars().all()
        if not rows:
            return 0

        # Group by student
        groups: dict[uuid.UUID | None, list[Metric30s]] = defaultdict(list)
        for r in rows:
            groups[r.student_id].append(r)

        emotions_keys = (
            "emotion_happy", "emotion_sad", "emotion_angry", "emotion_neutral",
            "emotion_surprise", "emotion_fear", "emotion_disgust", "emotion_confusion",
        )

        for student_id, items in groups.items():
            engs = [i.engagement_index for i in items if i.engagement_index is not None]
            atts = [i.attention_score for i in items if i.attention_score is not None]
            fats = [i.fatigue_estimate for i in items if i.fatigue_estimate is not None]

            avg_e = float(statistics.fmean(engs)) if engs else None
            avg_a = float(statistics.fmean(atts)) if atts else None
            avg_f = float(statistics.fmean(fats)) if fats else None

            # Dominant emotion: argmax of column averages
            emotion_avgs = {}
            for ek in emotions_keys:
                vals = [getattr(i, ek) for i in items if getattr(i, ek) is not None]
                if vals:
                    emotion_avgs[ek.replace("emotion_", "")] = statistics.fmean(vals)
            dom = max(emotion_avgs, key=emotion_avgs.get) if emotion_avgs else None

            peak_att_ts = None
            if atts:
                peak_idx = max(
                    range(len(items)),
                    key=lambda k: items[k].attention_score or -1,
                )
                peak_att_ts = items[peak_idx].window_start
            low_eng_ts = None
            if engs:
                low_idx = min(
                    range(len(items)),
                    key=lambda k: items[k].engagement_index
                    if items[k].engagement_index is not None
                    else 999,
                )
                low_eng_ts = items[low_idx].window_start

            oof_total = sum(
                (i.out_of_frame_ratio or 0.0) * 30.0 for i in items
            )
            confusion_peaks = sum(
                1 for i in items if (i.emotion_confusion or 0) > 0.4
            )

            # upsert
            stmt = pg_insert(SessionSummary).values(
                session_id=session_id,
                student_id=student_id,
                avg_attention=avg_a,
                avg_engagement=avg_e,
                avg_fatigue=avg_f,
                dominant_emotion=dom,
                peak_attention_timestamp=peak_att_ts,
                lowest_engagement_timestamp=low_eng_ts,
                total_out_of_frame_seconds=oof_total,
                confusion_peaks=confusion_peaks,
            ).on_conflict_do_update(
                constraint="uq_session_student_summary",
                set_={
                    "avg_attention": avg_a,
                    "avg_engagement": avg_e,
                    "avg_fatigue": avg_f,
                    "dominant_emotion": dom,
                    "peak_attention_timestamp": peak_att_ts,
                    "lowest_engagement_timestamp": low_eng_ts,
                    "total_out_of_frame_seconds": oof_total,
                    "confusion_peaks": confusion_peaks,
                },
            )
            await db.execute(stmt)
            written += 1

            if student_id is not None:
                # update subject profile
                sess_row = await db.execute(
                    select(ClassSession).where(ClassSession.id == session_id)
                )
                sess = sess_row.scalar_one_or_none()
                if sess and avg_e is not None:
                    await update_subject_profile(
                        db, student_id, sess.subject, avg_e, avg_a or 0.0, avg_f or 0.0
                    )

        await db.commit()
    return written


async def update_subject_profile(
    db: AsyncSession,
    student_id: uuid.UUID,
    subject: str,
    avg_engagement: float,
    avg_attention: float,
    avg_fatigue: float,
) -> None:
    """Running-average update of student × subject profile, recompute interest_score."""
    result = await db.execute(
        select(SubjectProfile).where(
            SubjectProfile.student_id == student_id,
            SubjectProfile.subject == subject,
        )
    )
    existing = result.scalar_one_or_none()

    if existing is None:
        sessions_count = 1
        new_e, new_a, new_f = avg_engagement, avg_attention, avg_fatigue
        sp = SubjectProfile(
            student_id=student_id,
            subject=subject,
            sessions_count=sessions_count,
            avg_engagement=new_e,
            avg_attention=new_a,
            avg_fatigue=new_f,
            interest_score=interest_score(new_e, new_a, new_f),
            last_updated=_utcnow(),
        )
        db.add(sp)
    else:
        n = existing.sessions_count or 0
        new_n = n + 1
        new_e = ((existing.avg_engagement or 0.0) * n + avg_engagement) / new_n
        new_a = ((existing.avg_attention or 0.0) * n + avg_attention) / new_n
        new_f = ((existing.avg_fatigue or 0.0) * n + avg_fatigue) / new_n
        existing.sessions_count = new_n
        existing.avg_engagement = new_e
        existing.avg_attention = new_a
        existing.avg_fatigue = new_f
        existing.interest_score = interest_score(new_e, new_a, new_f)
        existing.last_updated = _utcnow()


def interest_score(avg_eng: float, avg_att: float, avg_fat: float) -> float:
    """0..100 — used for orientation reports."""
    score = (
        max(-1.0, min(1.0, avg_eng)) * 50.0
        + max(0.0, min(1.0, avg_att)) * 30.0
        + (1.0 - max(0.0, min(1.0, avg_fat))) * 20.0
    )
    # Scale roughly to 0..100; engagement contributes -50..50
    score = max(0.0, min(100.0, score))
    return score
