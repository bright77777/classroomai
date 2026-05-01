"""Stream manager: maintains threaded RTSP/HTTP capture workers per camera."""
from __future__ import annotations

import asyncio
import logging
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
from sqlalchemy import select

from app.camera.frame_sampler import FrameSampler
from app.config import settings
from app.database import AsyncSessionLocal
from app.models.camera import Camera
from app.utils.security import decrypt_camera_password

logger = logging.getLogger(__name__)


@dataclass
class StreamWorker:
    camera_id: str
    stream_url: str
    fps_target: int = 4
    username: Optional[str] = None
    password: Optional[str] = None
    _thread: threading.Thread | None = field(default=None, init=False)
    _stop: threading.Event = field(default_factory=threading.Event, init=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False)
    _latest_frame: np.ndarray | None = field(default=None, init=False)
    _latest_ts: float = field(default=0.0, init=False)
    _sampler: FrameSampler = field(init=False)
    online: bool = field(default=False, init=False)
    last_error: Optional[str] = field(default=None, init=False)
    retries: int = field(default=0, init=False)

    def __post_init__(self):
        self._sampler = FrameSampler(self.fps_target)

    def _build_authed_url(self) -> str:
        """If credentials are provided and URL has no auth, inject them."""
        if not self.username or not self.password:
            return self.stream_url
        if "@" in self.stream_url.split("://", 1)[-1]:
            return self.stream_url
        try:
            scheme, rest = self.stream_url.split("://", 1)
            return f"{scheme}://{self.username}:{self.password}@{rest}"
        except ValueError:
            return self.stream_url

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run, name=f"stream-{self.camera_id}", daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2.0)

    def _run(self) -> None:
        # Mobile relay: frames are pushed externally via push_external_frame.
        # No capture loop, no FFMPEG. Just idle until stopped.
        if self.stream_url.startswith("mobile://"):
            self.online = True
            self.last_error = None
            while not self._stop.is_set():
                self._stop.wait(1.0)
            return

        # OpenCV imported lazily so tests don't require it
        try:
            import cv2  # type: ignore
        except ImportError:
            logger.error("OpenCV not available; stream %s disabled", self.camera_id)
            return

        url = self._build_authed_url()
        cap = None
        while not self._stop.is_set():
            if cap is None or not cap.isOpened():
                try:
                    cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
                    if not cap.isOpened():
                        raise RuntimeError("VideoCapture could not open stream")
                    self.online = True
                    self.last_error = None
                    self.retries = 0
                except Exception as exc:
                    self.online = False
                    self.last_error = str(exc)
                    self.retries += 1
                    if self.retries >= settings.CAMERA_MAX_RETRIES:
                        logger.error(
                            "Camera %s exceeded max retries; marking offline",
                            self.camera_id,
                        )
                        return
                    self._stop.wait(settings.CAMERA_RECONNECT_INTERVAL_SECONDS)
                    continue

            ok, frame = cap.read()
            if not ok or frame is None:
                self.online = False
                cap.release()
                cap = None
                self._stop.wait(settings.CAMERA_RECONNECT_INTERVAL_SECONDS)
                continue

            if self._sampler.should_emit():
                with self._lock:
                    self._latest_frame = frame
                    self._latest_ts = time.time()
            else:
                # tiny sleep to avoid 100% CPU on a fast source
                time.sleep(0.005)

        if cap is not None:
            cap.release()

    def get_frame(self) -> tuple[np.ndarray | None, float]:
        with self._lock:
            if self._latest_frame is None:
                return None, 0.0
            return self._latest_frame.copy(), self._latest_ts

    def push_external_frame(self, frame: np.ndarray) -> None:
        """Used by the mobile relay to inject decoded frames."""
        with self._lock:
            self._latest_frame = frame
            self._latest_ts = time.time()
            self.online = True


class StreamManager:
    """Process-wide registry of stream workers."""

    def __init__(self) -> None:
        self._workers: dict[str, StreamWorker] = {}
        self._lock = threading.Lock()

    async def bootstrap_from_db(self) -> None:
        """Load all active cameras from DB at startup and start workers."""
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(Camera).where(Camera.is_active.is_(True)))
            cameras = result.scalars().all()
            for cam in cameras:
                self.add_or_update(
                    camera_id=str(cam.id),
                    stream_url=cam.stream_url,
                    fps_target=cam.fps_target,
                    username=cam.username,
                    password=decrypt_camera_password(cam.password_encrypted),
                )

    def add_or_update(
        self,
        camera_id: str,
        stream_url: str,
        fps_target: int = 4,
        username: Optional[str] = None,
        password: Optional[str] = None,
    ) -> StreamWorker:
        with self._lock:
            existing = self._workers.get(camera_id)
            if existing:
                existing.stop()
            worker = StreamWorker(
                camera_id=camera_id,
                stream_url=stream_url,
                fps_target=fps_target,
                username=username,
                password=password,
            )
            self._workers[camera_id] = worker
            worker.start()
            return worker

    def remove(self, camera_id: str) -> None:
        with self._lock:
            worker = self._workers.pop(camera_id, None)
        if worker:
            worker.stop()

    def get(self, camera_id: str) -> StreamWorker | None:
        return self._workers.get(camera_id)

    def get_frame(self, camera_id: str) -> tuple[np.ndarray | None, float]:
        worker = self.get(camera_id)
        if not worker:
            return None, 0.0
        return worker.get_frame()

    def list_status(self) -> dict[str, dict]:
        return {
            cid: {
                "online": w.online,
                "last_error": w.last_error,
                "retries": w.retries,
                "fps_target": w.fps_target,
            }
            for cid, w in self._workers.items()
        }

    async def shutdown(self) -> None:
        with self._lock:
            workers = list(self._workers.values())
            self._workers.clear()
        for w in workers:
            w.stop()


stream_manager = StreamManager()
