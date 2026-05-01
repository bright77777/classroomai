"""Metrics service: queries for timelines, summaries, orientation reports."""
from __future__ import annotations

import statistics
import uuid
from collections import defaultdict
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.metric import Metric30s, SessionSummary, SubjectProfile
from app.models.session import ClassSession
from app.models.student import Student


async def list_session_metrics(
    db: AsyncSession, session_id: uuid.UUID
) -> list[Metric30s]:
    res = await db.execute(
        select(Metric30s)
        .where(Metric30s.session_id == session_id)
        .order_by(Metric30s.window_start)
    )
    return list(res.scalars().all())


async def session_timeline(
    db: AsyncSession, session_id: uuid.UUID, bucket_seconds: int = 60
) -> list[dict]:
    rows = await list_session_metrics(db, session_id)
    if not rows:
        return []
    # bucket by minute
    buckets: dict[int, list[Metric30s]] = defaultdict(list)
    base = rows[0].window_start
    for r in rows:
        idx = int((r.window_start - base).total_seconds() // bucket_seconds)
        buckets[idx].append(r)

    out = []
    for idx in sorted(buckets):
        items = buckets[idx]
        engs = [i.engagement_index for i in items if i.engagement_index is not None]
        atts = [i.attention_score for i in items if i.attention_score is not None]
        emotions_avg = {}
        for ek in (
            "happy", "sad", "angry", "neutral", "surprise",
            "fear", "disgust", "confusion",
        ):
            vals = [getattr(i, f"emotion_{ek}") for i in items if getattr(i, f"emotion_{ek}") is not None]
            if vals:
                emotions_avg[ek] = float(statistics.fmean(vals))
        dom = max(emotions_avg, key=emotions_avg.get) if emotions_avg else None
        out.append({
            "timestamp": items[0].window_start,
            "avg_engagement": float(statistics.fmean(engs)) if engs else 0.0,
            "avg_attention": float(statistics.fmean(atts)) if atts else 0.0,
            "dominant_emotion": dom,
        })
    return out


async def class_summary(db: AsyncSession, session_id: uuid.UUID) -> dict:
    rows = await list_session_metrics(db, session_id)
    if not rows:
        return {
            "students_count": 0,
            "avg_engagement": 0.0,
            "avg_attention": 0.0,
            "avg_fatigue": 0.0,
        }
    students = {r.student_id for r in rows if r.student_id is not None}
    engs = [r.engagement_index for r in rows if r.engagement_index is not None]
    atts = [r.attention_score for r in rows if r.attention_score is not None]
    fats = [r.fatigue_estimate for r in rows if r.fatigue_estimate is not None]
    return {
        "students_count": len(students) + len({r.anonymous_track_id for r in rows if r.anonymous_track_id}),
        "avg_engagement": float(statistics.fmean(engs)) if engs else 0.0,
        "avg_attention": float(statistics.fmean(atts)) if atts else 0.0,
        "avg_fatigue": float(statistics.fmean(fats)) if fats else 0.0,
    }


async def student_sessions_summary(
    db: AsyncSession, student_id: uuid.UUID
) -> list[dict]:
    res = await db.execute(
        select(SessionSummary, ClassSession)
        .join(ClassSession, ClassSession.id == SessionSummary.session_id)
        .where(SessionSummary.student_id == student_id)
        .order_by(ClassSession.started_at.desc())
    )
    out = []
    for summary, sess in res.all():
        out.append({
            "session_id": str(sess.id),
            "subject": sess.subject,
            "started_at": sess.started_at,
            "ended_at": sess.ended_at,
            "avg_engagement": summary.avg_engagement,
            "avg_attention": summary.avg_attention,
            "avg_fatigue": summary.avg_fatigue,
            "dominant_emotion": summary.dominant_emotion,
        })
    return out


async def student_subject_profiles(
    db: AsyncSession, student_id: uuid.UUID
) -> list[SubjectProfile]:
    res = await db.execute(
        select(SubjectProfile)
        .where(SubjectProfile.student_id == student_id)
        .order_by(SubjectProfile.interest_score.desc().nullslast())
    )
    return list(res.scalars().all())


async def build_orientation_report(
    db: AsyncSession, student_id: uuid.UUID
) -> dict[str, Any]:
    student_res = await db.execute(select(Student).where(Student.id == student_id))
    student = student_res.scalar_one_or_none()
    if student is None:
        return {}

    profiles = await student_subject_profiles(db, student_id)
    sorted_profiles = sorted(
        profiles, key=lambda p: p.interest_score or 0.0, reverse=True
    )
    top = [p.subject for p in sorted_profiles[:3]]
    bottom = [p.subject for p in sorted_profiles[-3:]] if len(sorted_profiles) > 3 else []

    if top:
        narrative = (
            f"Cet étudiant montre un intérêt marqué pour {', '.join(top)}. "
            f"Les indicateurs d'engagement et d'attention dans ces matières "
            f"sont supérieurs à la moyenne observée. "
        )
        if bottom:
            narrative += (
                f"À l'inverse, les matières {', '.join(bottom)} semblent susciter "
                f"moins d'engagement. Une discussion individuelle est recommandée "
                f"pour confirmer ces tendances."
            )
    else:
        narrative = (
            "Pas assez de données accumulées pour formuler une recommandation. "
            "Au moins 3 séances par matière sont nécessaires."
        )

    # Trends per subject — engagement per month from session_summaries (lightweight)
    trends: dict[str, list[dict]] = {}
    trends_res = await db.execute(
        select(SessionSummary, ClassSession)
        .join(ClassSession, ClassSession.id == SessionSummary.session_id)
        .where(SessionSummary.student_id == student_id)
        .order_by(ClassSession.started_at)
    )
    for summary, sess in trends_res.all():
        trends.setdefault(sess.subject, []).append({
            "started_at": sess.started_at,
            "avg_engagement": summary.avg_engagement,
            "avg_attention": summary.avg_attention,
        })

    return {
        "student_id": student_id,
        "student_name": f"{student.first_name} {student.last_name}",
        "class_group": student.class_group,
        "subject_profiles": profiles,
        "top_subjects": top,
        "bottom_subjects": bottom,
        "narrative_fr": narrative,
        "trends": trends,
    }
