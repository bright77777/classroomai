"""Lightweight ByteTrack-style tracker. IoU + simple Kalman position prediction."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np


def _iou(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> float:
    ax1, ay1, aw, ah = a
    bx1, by1, bw, bh = b
    ax2, ay2 = ax1 + aw, ay1 + ah
    bx2, by2 = bx1 + bw, by1 + bh
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
    inter = iw * ih
    union = aw * ah + bw * bh - inter
    return inter / union if union > 0 else 0.0


@dataclass
class Track:
    track_id: int
    bbox: tuple[int, int, int, int]
    last_seen_frame: int
    hits: int = 1
    confirmed: bool = False
    velocity: tuple[float, float] = (0.0, 0.0)

    def predict(self) -> tuple[int, int, int, int]:
        x, y, w, h = self.bbox
        return (int(x + self.velocity[0]), int(y + self.velocity[1]), w, h)


class ByteTracker:
    def __init__(
        self,
        iou_threshold: float = 0.3,
        max_age_frames: int = 30,
        min_hits_to_confirm: int = 3,
    ):
        self.iou_threshold = iou_threshold
        self.max_age_frames = max_age_frames
        self.min_hits_to_confirm = min_hits_to_confirm
        self._tracks: dict[int, Track] = {}
        self._next_id = 1
        self._frame_idx = 0

    def update(
        self, detections: list[tuple[int, int, int, int]]
    ) -> list[dict]:
        self._frame_idx += 1

        # Predict for each existing track
        track_ids = list(self._tracks.keys())
        predicted = {tid: self._tracks[tid].predict() for tid in track_ids}

        # Build cost matrix (1 - IoU)
        unmatched_dets = list(range(len(detections)))
        unmatched_tracks = list(track_ids)
        matches: list[tuple[int, int]] = []  # (track_id, det_idx)

        if detections and track_ids:
            cost = np.ones((len(track_ids), len(detections)), dtype=np.float32)
            for i, tid in enumerate(track_ids):
                for j, det in enumerate(detections):
                    iou = _iou(predicted[tid], det)
                    cost[i, j] = 1.0 - iou

            # Greedy matching (good enough for ~40 faces; avoids scipy.optimize dep)
            while unmatched_tracks and unmatched_dets:
                ti = min(
                    range(len(track_ids)),
                    key=lambda k: (
                        cost[k, :].min() if track_ids[k] in unmatched_tracks else 2.0
                    ),
                )
                if track_ids[ti] not in unmatched_tracks:
                    break
                row = cost[ti].copy()
                # mask already-matched dets
                for j in range(len(detections)):
                    if j not in unmatched_dets:
                        row[j] = 2.0
                dj = int(row.argmin())
                if row[dj] >= 1.0 - self.iou_threshold:
                    break
                tid = track_ids[ti]
                matches.append((tid, dj))
                unmatched_tracks.remove(tid)
                unmatched_dets.remove(dj)
                cost[ti, :] = 2.0
                cost[:, dj] = 2.0

        # Update matched tracks
        for tid, dj in matches:
            t = self._tracks[tid]
            new_bbox = detections[dj]
            ox, oy, _, _ = t.bbox
            nx, ny, _, _ = new_bbox
            t.velocity = (0.5 * t.velocity[0] + 0.5 * (nx - ox),
                          0.5 * t.velocity[1] + 0.5 * (ny - oy))
            t.bbox = new_bbox
            t.last_seen_frame = self._frame_idx
            t.hits += 1
            if t.hits >= self.min_hits_to_confirm:
                t.confirmed = True

        # Spawn new tracks for unmatched detections
        for j in unmatched_dets:
            tid = self._next_id
            self._next_id += 1
            self._tracks[tid] = Track(
                track_id=tid,
                bbox=detections[j],
                last_seen_frame=self._frame_idx,
            )

        # Expire stale tracks
        stale = [
            tid
            for tid, t in self._tracks.items()
            if (self._frame_idx - t.last_seen_frame) > self.max_age_frames
        ]
        for tid in stale:
            del self._tracks[tid]

        return [
            {
                "track_id": t.track_id,
                "bbox": t.bbox,
                "is_confirmed": t.confirmed,
                "hits": t.hits,
            }
            for t in self._tracks.values()
            if t.last_seen_frame == self._frame_idx
        ]

    def reset(self) -> None:
        self._tracks.clear()
        self._next_id = 1
        self._frame_idx = 0
