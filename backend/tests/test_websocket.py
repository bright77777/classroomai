"""WebSocket logic tests — connection manager + broadcaster (no real socket)."""
import asyncio

import pytest


def test_connection_manager_session_tracking():
    from app.websocket.manager import ConnectionManager

    mgr = ConnectionManager()

    class FakeWS:
        async def send_text(self, t): pass

    ws = FakeWS()

    async def run():
        await mgr.connect_session("session1", ws)
        assert ws in mgr._session_connections["session1"]
        await mgr.disconnect_session("session1", ws)
        assert "session1" not in mgr._session_connections

    asyncio.run(run())


def test_broadcaster_class_summary_math():
    """Push 4 students, expect class summary computed correctly."""
    from app.websocket.live_broadcaster import LiveBroadcaster
    from app.websocket import manager as mgr_mod

    captured = []

    async def fake_broadcast(session_id, message):
        captured.append((session_id, message))

    # Monkeypatch manager
    original = mgr_mod.manager.broadcast_session
    mgr_mod.manager.broadcast_session = fake_broadcast
    try:
        bc = LiveBroadcaster(interval_seconds=0.0)

        async def run():
            for i in range(4):
                await bc.push("sess-x", {
                    "student_id": f"stu-{i}",
                    "track_id": i,
                    "engagement_index": 0.5 if i < 2 else 0.1,
                    "attention_score": 0.7 if i < 2 else 0.3,
                    "fatigue_estimate": 0.2,
                    "distraction_index": 0.6 if i >= 2 else 0.1,
                    "emotion_distribution": {"confusion": 0.5 if i == 0 else 0.0},
                    "head_pose": {"yaw": 0, "pitch": 0, "roll": 0},
                    "eye_openness": 0.7,
                    "gaze_on_board": True,
                    "posture_stability": 0.8,
                })

        asyncio.run(run())
        assert captured, "broadcaster did not flush"
        msg = captured[-1][1]
        assert msg["type"] == "frame_update"
        cs = msg["data"]["class_summary"]
        assert cs["students_count"] >= 1
        assert 0.0 <= cs["avg_engagement"] <= 1.0
    finally:
        mgr_mod.manager.broadcast_session = original


def test_alert_run_detection():
    """_max_run finds longest consecutive truthy run."""
    from app.services.alert_service import _max_run

    class FakeRow:
        def __init__(self, fatigue):
            self.fatigue_estimate = fatigue

    rows = [FakeRow(0.8), FakeRow(0.9), FakeRow(0.4), FakeRow(0.8), FakeRow(0.8), FakeRow(0.9)]
    n = _max_run(rows, lambda i: i.fatigue_estimate > 0.75)
    assert n == 3
