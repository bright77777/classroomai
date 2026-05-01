"""Live broadcaster — debounces per-frame updates to 1 message/s per session.

Maintains a per-session buffer of student frames, and flushes at most once
per second a coalesced 'frame_update' to the WebSocket manager.
"""
from __future__ import annotations

import asyncio
import logging
import time
from collections import defaultdict
from datetime import datetime, timezone

from app.models.user import UserRole
from app.websocket.manager import manager

logger = logging.getLogger(__name__)


class LiveBroadcaster:
    def __init__(self, interval_seconds: float = 1.0):
        self.interval_seconds = interval_seconds
        # per session: latest student frame indexed by student key
        self._buffers: dict[str, dict[str, dict]] = defaultdict(dict)
        self._last_flush: dict[str, float] = defaultdict(float)
        self._lock = asyncio.Lock()
        self._task: asyncio.Task | None = None
        self._stop = False

    async def push(self, session_id: str, frame: dict) -> None:
        student_key = (
            str(frame.get("student_id"))
            if frame.get("student_id")
            else (frame.get("anonymous_id") or f"anon_{frame.get('track_id')}")
        )
        async with self._lock:
            self._buffers[session_id][student_key] = frame
        await self._maybe_flush(session_id)

    async def _maybe_flush(self, session_id: str) -> None:
        now = time.monotonic()
        if now - self._last_flush[session_id] < self.interval_seconds:
            return
        async with self._lock:
            students = list(self._buffers.get(session_id, {}).values())
            self._buffers[session_id].clear()
            self._last_flush[session_id] = now
        if not students:
            return

        engs = [s.get("engagement_index", 0.0) for s in students]
        atts = [s.get("attention_score", 0.0) for s in students]
        dists = [s.get("distraction_index", 0.0) for s in students]
        confs = [s.get("emotion_distribution", {}).get("confusion", 0.0) for s in students]
        n = len(students)
        avg_eng = sum(engs) / n if n else 0.0
        avg_att = sum(atts) / n if n else 0.0
        # Average-based percentages (smooth, intuitive at any class size, including 1-student demos).
        pct_attentive = (sum(atts) / n) * 100.0 if n else 0.0
        pct_distracted = (sum(dists) / n) * 100.0 if n else 0.0
        pct_confused = (sum(confs) / n) * 100.0 if n else 0.0

        print(
            f"[LIVE] sess={session_id[:8]} n={n} att={avg_att:.2f} eng={avg_eng:.2f} "
            f"dist_max={max(dists) if dists else 0.0:.2f} "
            f"conf_max={max(confs) if confs else 0.0:.2f} "
            f"oof_max={max((s.get('out_of_frame', False) for s in students), default=False)} "
            f"h2f_max={max((s.get('hand_to_face', False) for s in students), default=False)}",
            flush=True,
        )

        message = {
            "type": "frame_update",
            "data": {
                "students": students,
                "class_summary": {
                    "avg_engagement": avg_eng,
                    "avg_attention": avg_att,
                    "pct_attentive": pct_attentive,
                    "pct_distracted": pct_distracted,
                    "pct_confused": pct_confused,
                    "students_count": n,
                },
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        }
        await manager.broadcast_session(session_id, message)

    async def push_alert(self, session_id: str, alert_payload: dict) -> None:
        message = {"type": "alert", "data": alert_payload}
        await manager.broadcast_session(session_id, message)
        await manager.broadcast_role(UserRole.psychologue, message)
        await manager.broadcast_role(UserRole.admin, message)


broadcaster = LiveBroadcaster(interval_seconds=1.0)
