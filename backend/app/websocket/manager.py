"""WebSocket connection manager + dashboard live stream endpoint."""
from __future__ import annotations

import asyncio
import json
import logging
import uuid
from typing import Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, status
from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.user import User, UserRole
from app.utils.security import decode_token

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Tracks websockets per session_id and per role."""

    def __init__(self) -> None:
        self._session_connections: dict[str, set[WebSocket]] = {}
        self._role_connections: dict[UserRole, set[WebSocket]] = {}
        self._lock = asyncio.Lock()

    async def connect_session(self, session_id: str, ws: WebSocket) -> None:
        async with self._lock:
            self._session_connections.setdefault(session_id, set()).add(ws)

    async def disconnect_session(self, session_id: str, ws: WebSocket) -> None:
        async with self._lock:
            conns = self._session_connections.get(session_id)
            if conns:
                conns.discard(ws)
                if not conns:
                    self._session_connections.pop(session_id, None)

    async def connect_role(self, role: UserRole, ws: WebSocket) -> None:
        async with self._lock:
            self._role_connections.setdefault(role, set()).add(ws)

    async def disconnect_role(self, role: UserRole, ws: WebSocket) -> None:
        async with self._lock:
            conns = self._role_connections.get(role)
            if conns:
                conns.discard(ws)

    async def broadcast_session(self, session_id: str, message: dict) -> None:
        text = json.dumps(message, default=str)
        async with self._lock:
            conns = list(self._session_connections.get(session_id, []))
        for ws in conns:
            try:
                await ws.send_text(text)
            except Exception:
                await self.disconnect_session(session_id, ws)

    async def broadcast_role(self, role: UserRole, message: dict) -> None:
        text = json.dumps(message, default=str)
        async with self._lock:
            conns = list(self._role_connections.get(role, []))
        for ws in conns:
            try:
                await ws.send_text(text)
            except Exception:
                await self.disconnect_role(role, ws)


manager = ConnectionManager()


async def _user_from_token(token: str) -> Optional[User]:
    try:
        payload = decode_token(token)
    except ValueError:
        return None
    if payload.get("type") != "access":
        return None
    user_id = payload.get("sub")
    if not user_id:
        return None
    try:
        uid = uuid.UUID(user_id)
    except (ValueError, TypeError):
        return None
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User).where(User.id == uid))
        user = result.scalar_one_or_none()
    if not user or not user.is_active:
        return None
    return user


def register_websocket_routes(app: FastAPI) -> None:
    @app.websocket("/ws/session/{session_id}")
    async def session_ws(ws: WebSocket, session_id: str, token: str | None = None):
        if not token:
            await ws.close(code=status.WS_1008_POLICY_VIOLATION)
            return
        user = await _user_from_token(token)
        if user is None:
            await ws.close(code=status.WS_1008_POLICY_VIOLATION)
            return

        await ws.accept()
        await manager.connect_session(session_id, ws)
        await manager.connect_role(user.role, ws)
        try:
            await ws.send_text(json.dumps({
                "type": "session_status",
                "data": {"status": "connected", "session_id": session_id},
            }))
            while True:
                # We don't expect client→server messages, but keep-alive
                msg = await ws.receive_text()
                if msg == "ping":
                    await ws.send_text(json.dumps({"type": "pong"}))
        except WebSocketDisconnect:
            pass
        finally:
            await manager.disconnect_session(session_id, ws)
            await manager.disconnect_role(user.role, ws)
