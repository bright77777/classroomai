"""Per-camera vision pipeline orchestrator. Runs in a worker thread/asyncio task."""
from __future__ import annotations

import asyncio
import json
import logging
import threading
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import numpy as np

from app.camera.stream_manager import stream_manager
from app.config import settings
from app.vision import aggregator
from app.vision.emotion_analyzer import EmotionAnalyzer
from app.vision.engagement_calculator import EngagementCalculator
from app.vision.face_detector import FaceDetector
from app.vision.gaze_analyzer import GazeAnalyzer
from app.vision.gesture_analyzer import GestureAnalyzer
from app.vision.identifier import face_identifier
from app.vision.tracker import ByteTracker

logger = logging.getLogger(__name__)


@dataclass
class CameraPipelineState:
    session_id: str
    camera_id: str
    detector: FaceDetector = field(default_factory=FaceDetector)
    tracker: ByteTracker = field(default_factory=ByteTracker)
    emotion: EmotionAnalyzer = field(default_factory=EmotionAnalyzer)
    gaze: GazeAnalyzer = field(default_factory=GazeAnalyzer)
    gesture: GestureAnalyzer = field(default_factory=GestureAnalyzer)
    engagement: EngagementCalculator = field(default_factory=EngagementCalculator)
    blink_history: dict[int | str, deque] = field(default_factory=dict)
    stop_event: threading.Event = field(default_factory=threading.Event)
    thread: threading.Thread | None = None


class PipelineRunner:
    """Manages running pipelines per (session, camera)."""

    def __init__(self):
        self._states: dict[tuple[str, str], CameraPipelineState] = {}
        self._lock = threading.Lock()
        self._loop: asyncio.AbstractEventLoop | None = None

    def attach_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def start(self, session_id: str, camera_id: str) -> None:
        key = (session_id, camera_id)
        with self._lock:
            if key in self._states:
                return
            state = CameraPipelineState(session_id=session_id, camera_id=camera_id)
            self._states[key] = state
            t = threading.Thread(
                target=self._run_camera, args=(state,),
                name=f"pipeline-{session_id[:8]}-{camera_id[:8]}",
                daemon=True,
            )
            state.thread = t
            t.start()

    def stop(self, session_id: str, camera_id: str | None = None) -> None:
        with self._lock:
            keys = [
                k for k in self._states
                if k[0] == session_id and (camera_id is None or k[1] == camera_id)
            ]
        for k in keys:
            state = self._states.get(k)
            if not state:
                continue
            state.stop_event.set()
            if state.thread:
                state.thread.join(timeout=2.0)
            with self._lock:
                self._states.pop(k, None)

    def stop_all(self) -> None:
        with self._lock:
            keys = list(self._states.keys())
        for sid, cid in keys:
            self.stop(sid, cid)

    def _run_camera(self, state: CameraPipelineState) -> None:
        worker = stream_manager.get(state.camera_id)
        if worker is None:
            logger.warning(
                "Pipeline started but no stream worker for camera %s", state.camera_id
            )
            return

        last_processed_ts = 0.0
        while not state.stop_event.is_set():
            frame, ts = worker.get_frame()
            if frame is None or ts == last_processed_ts:
                time.sleep(0.05)
                continue
            last_processed_ts = ts
            try:
                self._process_frame(state, frame)
            except Exception as exc:  # pragma: no cover
                logger.exception("Pipeline error: %s", exc)

    def _process_frame(self, state: CameraPipelineState, frame: np.ndarray) -> None:
        detections = state.detector.detect(frame)
        bboxes = [d.bbox for d in detections]
        tracks = state.tracker.update(bboxes)

        if not tracks:
            return

        # Build track → detection map by IoU
        det_map: dict[int, int] = {}
        for tk in tracks:
            tx, ty, tw, th = tk["bbox"]
            best_iou, best_j = 0.0, -1
            for j, d in enumerate(detections):
                dx, dy, dw, dh = d.bbox
                ix1 = max(tx, dx); iy1 = max(ty, dy)
                ix2 = min(tx + tw, dx + dw); iy2 = min(ty + th, dy + dh)
                inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
                union = tw * th + dw * dh - inter
                iou = inter / union if union > 0 else 0.0
                if iou > best_iou:
                    best_iou, best_j = iou, j
            if best_j >= 0:
                det_map[tk["track_id"]] = best_j

        # Detect hands once per frame
        hand_landmarks_list = state.gesture.detect_hands(frame)

        for tk in tracks:
            tid = tk["track_id"]
            j = det_map.get(tid)
            face_present = j is not None
            face_det = detections[j] if face_present else None
            face_bbox = tk["bbox"]

            # Identification
            student_uuid = None
            anonymous_id: str | None = None
            if face_det is not None:
                emb = face_identifier.extract_embedding(face_det.face_crop)
                if emb is not None:
                    ident = face_identifier.identify(emb, tid)
                    student_uuid = ident.student_id
                    anonymous_id = ident.anonymous_id
                else:
                    anonymous_id = f"anon_{tid}"
            else:
                anonymous_id = f"anon_{tid}"

            # Emotion
            if face_det is not None:
                emotions = state.emotion.analyze(face_det.face_crop)
            else:
                emotions = {
                    k: 0.0 for k in (
                        "happy","sad","angry","neutral","surprise","fear","disgust","confusion"
                    )
                }
                emotions["neutral"] = 1.0

            # Gaze
            if face_det is not None:
                gaze = state.gaze.analyze(
                    face_det.landmarks_px, frame.shape[:2], tid
                )
            else:
                from app.vision.gaze_analyzer import GazeResult
                gaze = GazeResult(0.0, 0.0, 0.0, 0.0, False, False)

            # Gesture
            gesture = state.gesture.analyze(
                tid, face_bbox, hand_landmarks_list, face_present
            )

            # Blink rate over last 60 frames
            bh = state.blink_history.setdefault(tid, deque(maxlen=60))
            bh.append(1 if gaze.blink else 0)
            blink_rate = (sum(bh) / max(len(bh), 1)) * 60.0  # blinks/min approx

            scores = state.engagement.compute(
                track_id=tid,
                yaw=gaze.yaw,
                pitch=gaze.pitch,
                eye_openness=gaze.eye_openness,
                gaze_on_board=gaze.gaze_on_board,
                emotions=emotions,
                blink_rate=blink_rate,
                out_of_frame_ratio=1.0 if gesture.out_of_frame else 0.0,
                hand_to_face_ratio=1.0 if gesture.hand_to_face else 0.0,
                posture_stability=gesture.posture_stability,
            )

            frame_dict = {
                "student_id": student_uuid,
                "anonymous_id": anonymous_id,
                "track_id": tid,
                "bbox": list(face_bbox),
                "engagement_index": scores.engagement_index,
                "attention_score": scores.attention_score,
                "fatigue_estimate": scores.fatigue_estimate,
                "distraction_index": scores.distraction_index,
                "emotion_distribution": emotions,
                "head_pose": {"yaw": gaze.yaw, "pitch": gaze.pitch, "roll": gaze.roll},
                "eye_openness": gaze.eye_openness,
                "gaze_on_board": gaze.gaze_on_board,
                "posture_stability": gesture.posture_stability,
                "hand_to_face": gesture.hand_to_face,
                "out_of_frame": gesture.out_of_frame,
                "blink": gaze.blink,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

            # Push to aggregator buffer (sync, in-memory)
            aggregator.push_frame_metrics(state.session_id, state.camera_id, frame_dict)

            # Push to live broadcaster (async)
            self._publish_live(state.session_id, frame_dict)

    def _publish_live(self, session_id: str, frame_dict: dict[str, Any]) -> None:
        if self._loop is None:
            return
        try:
            from app.websocket.live_broadcaster import broadcaster

            payload = _serialize_frame(frame_dict)
            asyncio.run_coroutine_threadsafe(
                broadcaster.push(session_id, payload), self._loop
            )
        except Exception:  # pragma: no cover
            pass


def _serialize_frame(d: dict[str, Any]) -> dict[str, Any]:
    out = dict(d)
    if isinstance(out.get("student_id"), uuid.UUID):
        out["student_id"] = str(out["student_id"])
    return out


pipeline_runner = PipelineRunner()
