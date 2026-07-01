from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


EditMode = Literal["text_to_video", "image_to_video", "video_to_video"]
FootageType = Literal["image", "video"]
JobStatus = Literal["queued", "running", "completed", "failed"]


class FootageInput(BaseModel):
    type: FootageType
    path: str


class MaskInput(BaseModel):
    path: str
    description: str | None = None


class VCURequest(BaseModel):
    task_id: str
    mode: EditMode
    text: str = Field(min_length=1)
    footage: FootageInput | None = None
    mask: MaskInput | None = None
    backend: str = "mock"
    created_at: datetime = Field(default_factory=datetime.utcnow)


class VCUResult(VCURequest):
    status: JobStatus = "queued"
    output: str | None = None
    error: str | None = None
    external_generator: str | None = None
    external_generator_url: str | None = None
    job_record_path: str | None = None
    completed_at: datetime | None = None
