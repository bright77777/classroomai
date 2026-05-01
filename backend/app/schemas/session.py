"""Session schemas."""
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.session import SessionStatus


class SessionCreate(BaseModel):
    subject: str = Field(min_length=1, max_length=100)
    camera_ids: list[uuid.UUID] = Field(min_length=1)
    notes: str | None = None


class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    subject: str
    teacher_id: uuid.UUID
    camera_ids: list[uuid.UUID]
    started_at: datetime
    ended_at: datetime | None
    status: SessionStatus
    notes: str | None


class SessionLiveSnapshot(BaseModel):
    session_id: uuid.UUID
    students: list[dict]
    class_summary: dict
    timestamp: datetime
