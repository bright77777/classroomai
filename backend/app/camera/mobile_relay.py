"""Mobile relay: receives JPEG frames over WebSocket from a phone camera."""
from __future__ import annotations

import logging

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, status

from app.camera.stream_manager import stream_manager
from app.utils.security import decode_token

logger = logging.getLogger(__name__)


def register_mobile_relay(app: FastAPI) -> None:
    @app.websocket("/ws/camera/mobile/{token}")
    async def mobile_ws(ws: WebSocket, token: str):
        try:
            payload = decode_token(token)
        except ValueError:
            await ws.close(code=status.WS_1008_POLICY_VIOLATION)
            return
        if payload.get("type") != "mobile_relay":
            await ws.close(code=status.WS_1008_POLICY_VIOLATION)
            return

        camera_id = payload.get("sub")
        if not camera_id:
            await ws.close(code=status.WS_1008_POLICY_VIOLATION)
            return

        await ws.accept()

        # Ensure a worker exists for this camera (placeholder URL since stream is pushed)
        worker = stream_manager.get(camera_id)
        if worker is None:
            worker = stream_manager.add_or_update(
                camera_id=camera_id,
                stream_url="mobile://relay",
                fps_target=4,
            )

        try:
            import cv2  # type: ignore
            import numpy as np
        except ImportError:
            await ws.close(code=status.WS_1011_INTERNAL_ERROR)
            return

        try:
            while True:
                msg = await ws.receive()
                if msg.get("type") == "websocket.disconnect":
                    break
                data = msg.get("bytes")
                if not data:
                    continue
                arr = np.frombuffer(data, dtype="uint8")
                frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                if frame is None:
                    continue
                worker.push_external_frame(frame)
        except WebSocketDisconnect:
            return
        except Exception as exc:  # pragma: no cover
            logger.exception("Mobile relay error: %s", exc)
            try:
                await ws.close()
            except Exception:
                pass
