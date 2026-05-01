"""Camera management router (admin only)."""
from __future__ import annotations

import asyncio
import base64
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.camera.stream_manager import stream_manager
from app.config import settings
from app.database import get_db
from app.models.camera import Camera
from app.models.user import User
from app.schemas.camera import (
    CameraCreate,
    CameraOut,
    CameraTestResult,
    CameraUpdate,
    MobileTokenOut,
)
from app.utils.rbac import require_admin
from app.utils.security import (
    create_mobile_relay_token,
    decrypt_camera_password,
    encrypt_camera_password,
)

router = APIRouter(prefix="/cameras", tags=["cameras"])


def _to_out(cam: Camera) -> CameraOut:
    status_info = stream_manager.list_status().get(str(cam.id), {})
    out = CameraOut.model_validate(cam)
    out.online = bool(status_info.get("online", False))
    return out


@router.get("/", response_model=list[CameraOut])
async def list_cameras(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[CameraOut]:
    res = await db.execute(select(Camera).order_by(Camera.created_at.desc()))
    return [_to_out(c) for c in res.scalars().all()]


@router.post("/", response_model=CameraOut, status_code=status.HTTP_201_CREATED)
async def create_camera(
    payload: CameraCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> CameraOut:
    cam = Camera(
        name=payload.name,
        stream_url=payload.stream_url,
        username=payload.username,
        password_encrypted=encrypt_camera_password(payload.password),
        fps_target=payload.fps_target,
        resolution_width=payload.resolution_width,
        resolution_height=payload.resolution_height,
    )
    db.add(cam)
    await db.commit()
    await db.refresh(cam)

    stream_manager.add_or_update(
        camera_id=str(cam.id),
        stream_url=cam.stream_url,
        fps_target=cam.fps_target,
        username=cam.username,
        password=payload.password,
    )
    return _to_out(cam)


@router.get("/{cam_id}", response_model=CameraOut)
async def get_camera(
    cam_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> CameraOut:
    res = await db.execute(select(Camera).where(Camera.id == cam_id))
    cam = res.scalar_one_or_none()
    if not cam:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Caméra introuvable")
    return _to_out(cam)


@router.put("/{cam_id}", response_model=CameraOut)
async def update_camera(
    cam_id: uuid.UUID,
    payload: CameraUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> CameraOut:
    res = await db.execute(select(Camera).where(Camera.id == cam_id))
    cam = res.scalar_one_or_none()
    if not cam:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Caméra introuvable")

    data = payload.model_dump(exclude_unset=True)
    new_password = data.pop("password", None)
    for k, v in data.items():
        setattr(cam, k, v)
    if new_password is not None:
        cam.password_encrypted = encrypt_camera_password(new_password) if new_password else None
    await db.commit()
    await db.refresh(cam)

    stream_manager.add_or_update(
        camera_id=str(cam.id),
        stream_url=cam.stream_url,
        fps_target=cam.fps_target,
        username=cam.username,
        password=decrypt_camera_password(cam.password_encrypted),
    )
    return _to_out(cam)


@router.delete("/{cam_id}", status_code=status.HTTP_204_NO_CONTENT, response_model=None)
async def delete_camera(
    cam_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> None:
    res = await db.execute(select(Camera).where(Camera.id == cam_id))
    cam = res.scalar_one_or_none()
    if not cam:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Caméra introuvable")
    await db.delete(cam)
    await db.commit()
    stream_manager.remove(str(cam_id))


@router.post("/{cam_id}/test", response_model=CameraTestResult)
async def test_camera(
    cam_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> CameraTestResult:
    res = await db.execute(select(Camera).where(Camera.id == cam_id))
    cam = res.scalar_one_or_none()
    if not cam:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Caméra introuvable")

    # Wait briefly for the worker to grab a frame
    worker = stream_manager.get(str(cam.id))
    if worker is None:
        worker = stream_manager.add_or_update(
            camera_id=str(cam.id),
            stream_url=cam.stream_url,
            fps_target=cam.fps_target,
            username=cam.username,
            password=decrypt_camera_password(cam.password_encrypted),
        )

    start = time.monotonic()
    frame = None
    for _ in range(50):
        frame, _ts = worker.get_frame()
        if frame is not None:
            break
        await asyncio.sleep(0.1)
    latency = int((time.monotonic() - start) * 1000)
    if frame is None:
        return CameraTestResult(
            ok=False, latency_ms=latency, error=worker.last_error or "Pas de frame"
        )
    return CameraTestResult(ok=True, latency_ms=latency)


@router.get("/{cam_id}/snapshot")
async def snapshot(
    cam_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> dict:
    res = await db.execute(select(Camera).where(Camera.id == cam_id))
    cam = res.scalar_one_or_none()
    if not cam:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Caméra introuvable")
    worker = stream_manager.get(str(cam.id))
    if not worker:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="Caméra non démarrée")
    frame, _ts = worker.get_frame()
    if frame is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="Aucun cliché disponible")
    try:
        import cv2  # type: ignore
        ok, buf = cv2.imencode(".jpg", frame)
        if not ok:
            raise RuntimeError("encodage JPEG échoué")
        b64 = base64.b64encode(buf.tobytes()).decode("ascii")
        return {"image_base64": b64, "mime": "image/jpeg"}
    except ImportError:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail="OpenCV indisponible")


@router.post("/mobile/token", response_model=MobileTokenOut)
async def mobile_token(
    name: str = "Caméra mobile",
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> MobileTokenOut:
    """Generate a short-lived JWT for a phone-camera relay.

    Persists a real Camera row (stream_url='mobile://relay') so the camera
    can be selected when starting a session.
    """
    cam = Camera(
        name=name,
        stream_url="mobile://relay",
        fps_target=4,
        is_active=True,
    )
    db.add(cam)
    await db.commit()
    await db.refresh(cam)

    stream_manager.add_or_update(
        camera_id=str(cam.id),
        stream_url=cam.stream_url,
        fps_target=cam.fps_target,
    )

    token, expires_at = create_mobile_relay_token(str(cam.id), hours=8)
    return MobileTokenOut(
        token=token,
        ws_url=f"/ws/camera/mobile/{token}",
        expires_at=expires_at,
    )
