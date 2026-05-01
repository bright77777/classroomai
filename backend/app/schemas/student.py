"""Student schemas."""
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class StudentBase(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    student_code: str = Field(min_length=1, max_length=50)
    class_group: str | None = Field(default=None, max_length=50)


class StudentCreate(StudentBase):
    pass


class StudentUpdate(BaseModel):
    first_name: str | None = Field(default=None, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)
    class_group: str | None = Field(default=None, max_length=50)


class StudentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    first_name: str
    last_name: str
    student_code: str
    class_group: str | None
    enrollment_images_count: int
    has_embedding: bool = False
    created_at: datetime


class EmbeddingStatus(BaseModel):
    images_count: int
    is_ready: bool
    min_required: int = 3
    recommended: int = 5
