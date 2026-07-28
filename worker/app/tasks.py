import os

from worker.app.celery_app import celery_app
from worker.app.transcribe import run_transcription


@celery_app.task(name="transcribe_task", bind=True, max_retries=2)
def transcribe_task(self, task_id: str, video_object: str, model_name: str, hf_token: str):
    try:
        run_transcription(task_id, video_object, model_name, hf_token)
        return {"task_id": task_id, "status": "done"}
    except Exception as e:
        raise self.retry(exc=e, countdown=60)
