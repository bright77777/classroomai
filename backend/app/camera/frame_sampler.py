"""Frame sampler — throttles a stream to a target FPS."""
import time
from dataclasses import dataclass
from typing import Optional

import numpy as np


@dataclass
class SampledFrame:
    frame: np.ndarray
    timestamp: float
    camera_id: str


class FrameSampler:
    """Time-based sampler: drops frames so we get at most fps_target per second."""

    def __init__(self, fps_target: int = 4):
        self.fps_target = max(1, min(fps_target, 30))
        self._min_interval = 1.0 / self.fps_target
        self._last_emit = 0.0

    def should_emit(self, now: Optional[float] = None) -> bool:
        now = now if now is not None else time.monotonic()
        if (now - self._last_emit) >= self._min_interval:
            self._last_emit = now
            return True
        return False

    def reset(self) -> None:
        self._last_emit = 0.0

    def update_fps(self, fps_target: int) -> None:
        self.fps_target = max(1, min(fps_target, 30))
        self._min_interval = 1.0 / self.fps_target
