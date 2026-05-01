"""Camera schemas."""
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CameraBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    stream_url: str = Field(min_length=1, max_length=500)
    username: str | None = Field(default=None, max_length=100)
    fps_target: int = Field(default=4, ge=1, le=15)
    resolution_width: int = Field(default=1280, ge=320, le=3840)
    resolution_height: int = Field(default=720, ge=240, le=2160)


class CameraCreate(CameraBase):
    password: str | None = None


class CameraUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=100)
    stream_url: str | None = Field(default=None, max_length=500)
    username: str | None = None
    password: str | None = None
    fps_target: int | None = Field(default=None, ge=1, le=15)
    resolution_width: int | None = None
    resolution_height: int | None = None
    is_active: bool | None = None


class CameraOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    stream_url: str
    username: str | None
    is_active: bool
    fps_target: int
    resolution_width: int
    resolution_height: int
    created_at: datetime
    online: bool = False
    latency_ms: int | None = None


class CameraTestResult(BaseModel):
    ok: bool
    latency_ms: int | None = None
    error: str | None = None


class MobileTokenOut(BaseModel):
    token: str
    ws_url: str
    expires_at: datetime
