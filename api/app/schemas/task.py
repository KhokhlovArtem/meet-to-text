from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional


class TaskStatus(BaseModel):
    task_id: UUID
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    error: Optional[str] = None


class TaskResult(BaseModel):
    task_id: UUID
    status: str
    txt_url: Optional[str] = None
    json_url: Optional[str] = None
    srt_url: Optional[str] = None
    vtt_url: Optional[str] = None
    error: Optional[str] = None


class TranscribeResponse(BaseModel):
    task_id: UUID
    status: str
