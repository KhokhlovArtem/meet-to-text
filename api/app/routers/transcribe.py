import uuid
from datetime import datetime, timezone
from pathlib import Path

from celery.result import AsyncResult
from fastapi import APIRouter, UploadFile, File, HTTPException

from api.app.config import settings
from api.app.schemas.task import TranscribeResponse, TaskStatus, TaskResult
from api.app.utils.storage import (
    upload_video,
    get_result_url,
    download_result,
    result_exists,
)
from api.app.celery_app import celery_app

router = APIRouter(prefix="/api", tags=["transcribe"])

ALLOWED_EXTENSIONS = {".mp4", ".webm", ".avi", ".mov"}


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe(file: UploadFile = File(...)):
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Неподдерживаемый формат: {ext}")

    task_id = str(uuid.uuid4())
    content = await file.read()

    object_name = upload_video(task_id, file.filename, content, len(content))

    celery_app.send_task(
        "transcribe_task",
        args=[task_id, object_name, settings.whisper_model, settings.hf_token],
    )

    return TranscribeResponse(task_id=uuid.UUID(task_id), status="pending")


@router.get("/status/{task_id}", response_model=TaskStatus)
async def get_status(task_id: str):
    result = AsyncResult(task_id, app=celery_app)

    state = result.state
    if state == "PENDING":
        status = "pending"
    elif state in ("PROGRESS", "STARTED"):
        status = "processing"
    elif state == "SUCCESS":
        status = "done"
    elif state == "FAILURE":
        status = "error"
    else:
        status = "unknown"

    error = None
    if status == "error" and result.result:
        error = str(result.result)

    return TaskStatus(
        task_id=uuid.UUID(task_id),
        status=status,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        error=error,
    )


@router.get("/result/{task_id}", response_model=TaskResult)
async def get_result(task_id: str):
    result = AsyncResult(task_id, app=celery_app)

    if result.state == "PENDING":
        raise HTTPException(400, "Задача ещё не выполнена")

    if result.state == "FAILURE":
        return TaskResult(
            task_id=uuid.UUID(task_id),
            status="error",
            error=str(result.result),
        )

    if result.state != "SUCCESS":
        raise HTTPException(400, f"Задача ещё не выполнена. Статус: {result.state}")

    return TaskResult(
        task_id=uuid.UUID(task_id),
        status="done",
        txt_url=get_result_url(task_id, "transcript.txt"),
        json_url=get_result_url(task_id, "transcript.json"),
        srt_url=get_result_url(task_id, "transcript.srt"),
        vtt_url=get_result_url(task_id, "transcript.vtt"),
    )


@router.get("/result/{task_id}/{filename}")
async def get_result_file(task_id: str, filename: str):
    if not result_exists(task_id, filename):
        raise HTTPException(404, "Файл не найден")

    data = download_result(task_id, filename)
    content_types = {
        ".txt": "text/plain",
        ".json": "application/json",
        ".srt": "text/plain",
        ".vtt": "text/vtt",
    }
    ext = Path(filename).suffix.lower()
    content_type = content_types.get(ext, "application/octet-stream")

    from fastapi.responses import Response
    return Response(content=data, media_type=content_type)
