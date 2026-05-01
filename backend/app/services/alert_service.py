"""Alert service: scans recent metrics_30s rows, fires alerts per the 5 rules."""
from __future__ import annotations

import logging
import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Iterable

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import AsyncSessionLocal
from app.models.alert import Alert, AlertSeverity, AlertType
from app.models.metric import Metric30s
from app.models.session import ClassSession, SessionStatus

logger = logging.getLogger(__name__)


ALERT_MESSAGES = {
    AlertType.FATIGUE_ELEVEE: "Niveau de fatigue élevé détecté chez {who} sur {n} fenêtres consécutives.",
    AlertType.DETRESSE_POSSIBLE: "Signaux de détresse possible chez {who} (tristesse/peur + faible engagement).",
    AlertType.DISTRACTION_PROLONGEE: "Distraction prolongée chez {who} sur {n} fenêtres consécutives.",
    AlertType.ABSENCE_PROLONGEE: "Absence prolongée du champ pour {who} sur {n} fenêtres.",
    AlertType.CONFUSION_COLLECTIVE: "Confusion collective détectée — {pct}% de la classe.",
}


async def scan_recent_metrics_for_alerts() -> int:
    """Run all alert checks on the latest active sessions; insert new alerts."""
    fired = 0
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=10)
    async with AsyncSessionLocal() as db:
        sess_res = await db.execute(
            select(ClassSession).where(ClassSession.status == SessionStatus.active)
        )
        sessions = sess_res.scalars().all()

        for sess in sessions:
            metrics_res = await db.execute(
                select(Metric30s)
                .where(
                    Metric30s.session_id == sess.id,
                    Metric30s.window_start >= cutoff,
                )
                .order_by(Metric30s.window_start)
            )
            rows = list(metrics_res.scalars().all())
            if not rows:
                continue

            # Group per student/anon track
            grouped: dict[str, list[Metric30s]] = defaultdict(list)
            for r in rows:
                key = str(r.student_id) if r.student_id else (r.anonymous_track_id or "unknown")
                grouped[key].append(r)

            # FATIGUE_ELEVEE — fatigue > 0.75 for 3+ windows
            for key, items in grouped.items():
                consec = _max_run(
                    items,
                    lambda i: (i.fatigue_estimate or 0.0) > settings.FATIGUE_ALERT_THRESHOLD,
                )
                if consec >= settings.FATIGUE_ALERT_CONSECUTIVE_WINDOWS:
                    fired += await _maybe_create(
                        db, sess.id, _student_uuid_or_none(items[-1]),
                        AlertType.FATIGUE_ELEVEE, AlertSeverity.warning,
                        ALERT_MESSAGES[AlertType.FATIGUE_ELEVEE].format(
                            who=_who_label(items[-1]), n=consec
                        ),
                    )

            # DETRESSE_POSSIBLE — (sad>0.4 OR fear>0.3) AND engagement<0.1 for 2+ windows
            for key, items in grouped.items():
                consec = _max_run(
                    items,
                    lambda i: (
                        ((i.emotion_sad or 0.0) > 0.4 or (i.emotion_fear or 0.0) > 0.3)
                        and (i.engagement_index or 1.0) < 0.1
                    ),
                )
                if consec >= 2:
                    fired += await _maybe_create(
                        db, sess.id, _student_uuid_or_none(items[-1]),
                        AlertType.DETRESSE_POSSIBLE, AlertSeverity.warning,
                        ALERT_MESSAGES[AlertType.DETRESSE_POSSIBLE].format(
                            who=_who_label(items[-1])
                        ),
                    )

            # DISTRACTION_PROLONGEE — distraction>0.7 for 5+ windows
            for key, items in grouped.items():
                consec = _max_run(
                    items, lambda i: (i.distraction_index or 0.0) > 0.7
                )
                if consec >= 5:
                    fired += await _maybe_create(
                        db, sess.id, _student_uuid_or_none(items[-1]),
                        AlertType.DISTRACTION_PROLONGEE, AlertSeverity.info,
                        ALERT_MESSAGES[AlertType.DISTRACTION_PROLONGEE].format(
                            who=_who_label(items[-1]), n=consec
                        ),
                    )

            # ABSENCE_PROLONGEE — out_of_frame_ratio>0.8 for 4+ windows
            for key, items in grouped.items():
                consec = _max_run(
                    items, lambda i: (i.out_of_frame_ratio or 0.0) > 0.8
                )
                if consec >= 4:
                    fired += await _maybe_create(
                        db, sess.id, _student_uuid_or_none(items[-1]),
                        AlertType.ABSENCE_PROLONGEE, AlertSeverity.info,
                        ALERT_MESSAGES[AlertType.ABSENCE_PROLONGEE].format(
                            who=_who_label(items[-1]), n=consec
                        ),
                    )

            # CONFUSION_COLLECTIVE — >50% with confusion>0.4 simultaneously (latest window)
            latest_ts = max(r.window_start for r in rows)
            latest_rows = [r for r in rows if r.window_start == latest_ts]
            if latest_rows:
                confused = sum(
                    1 for r in latest_rows if (r.emotion_confusion or 0) > 0.4
                )
                pct = confused / len(latest_rows) * 100.0
                if pct > 50.0:
                    fired += await _maybe_create(
                        db, sess.id, None,
                        AlertType.CONFUSION_COLLECTIVE, AlertSeverity.info,
                        ALERT_MESSAGES[AlertType.CONFUSION_COLLECTIVE].format(
                            pct=round(pct)
                        ),
                    )

        await db.commit()
    return fired


def _max_run(items: list[Metric30s], pred) -> int:
    best, cur = 0, 0
    for it in items:
        if pred(it):
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    return best


def _student_uuid_or_none(row: Metric30s) -> uuid.UUID | None:
    return row.student_id


def _who_label(row: Metric30s) -> str:
    if row.student_id:
        return f"étudiant {row.student_id}"
    return f"piste anonyme {row.anonymous_track_id or '?'}"


async def _maybe_create(
    db: AsyncSession,
    session_id: uuid.UUID,
    student_id: uuid.UUID | None,
    alert_type: AlertType,
    severity: AlertSeverity,
    message_fr: str,
) -> int:
    """Insert an alert unless the same (session, student, type) was fired in the last 5 min."""
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=5)
    stmt = (
        select(Alert.id)
        .where(
            Alert.session_id == session_id,
            Alert.alert_type == alert_type,
            Alert.triggered_at >= cutoff,
        )
        .limit(1)
    )
    if student_id is not None:
        stmt = stmt.where(Alert.student_id == student_id)
    existing = await db.execute(stmt)
    if existing.scalar_one_or_none():
        return 0

    alert = Alert(
        session_id=session_id,
        student_id=student_id,
        alert_type=alert_type,
        severity=severity,
        message_fr=message_fr,
    )
    db.add(alert)
    await db.flush()

    # Push live to broadcaster
    try:
        from app.websocket.live_broadcaster import broadcaster

        payload = {
            "id": str(alert.id),
            "session_id": str(session_id),
            "student_id": str(student_id) if student_id else None,
            "alert_type": alert_type.value,
            "severity": severity.value,
            "message": message_fr,
        }
        await broadcaster.push_alert(str(session_id), payload)
    except Exception:
        pass
    return 1


async def list_recent_alerts(
    db: AsyncSession, limit: int = 50
) -> list[Alert]:
    res = await db.execute(
        select(Alert).order_by(desc(Alert.triggered_at)).limit(limit)
    )
    return list(res.scalars().all())
