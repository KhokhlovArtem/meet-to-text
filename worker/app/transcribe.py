import json
import os
import tempfile
from pathlib import Path

import whisperx
from minio import Minio

minio_endpoint = os.getenv("MINIO_ENDPOINT", "minio:9000")
minio_access_key = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
minio_secret_key = os.getenv("MINIO_SECRET_KEY", "minioadmin")
minio_bucket = os.getenv("MINIO_BUCKET", "meet-to-text")


def _get_minio():
    return Minio(
        endpoint=minio_endpoint,
        access_key=minio_access_key,
        secret_key=minio_secret_key,
        secure=False,
    )


def _download_video(object_name: str, dest: Path):
    client = _get_minio()
    client.fget_object(minio_bucket, object_name, str(dest))


def _upload_result(task_id: str, filename: str, content: str):
    client = _get_minio()
    object_name = f"{task_id}/result/{filename}"
    client.put_object(
        bucket_name=minio_bucket,
        object_name=object_name,
        data=content.encode("utf-8"),
        length=len(content),
        content_type="text/plain",
    )


def run_transcription(task_id: str, video_object: str, model_name: str, hf_token: str):
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_dir_path = Path(tmp_dir)
        video_path = tmp_dir_path / "input.mp4"

        _download_video(video_object, video_path)

        device = "cpu"

        model = whisperx.load_model(model_name, device, compute_type="int8")

        audio = whisperx.load_audio(str(video_path))
        result = model.transcribe(audio, batch_size=16)

        if hf_token:
            diarize_model = whisperx.DiarizationPipeline(
                use_auth_token=hf_token,
                device=device,
            )
            diarize_segments = diarize_model(audio)
            result = whisperx.assign_word_speakers(diarize_segments, result)

        _upload_result(task_id, "transcript.txt", _format_txt(result))
        _upload_result(task_id, "transcript.json", _format_json(result))
        _upload_result(task_id, "transcript.srt", _format_srt(result))
        _upload_result(task_id, "transcript.vtt", _format_vtt(result))


def _format_txt(result: dict) -> str:
    lines = []
    for seg in result.get("segments", []):
        speaker = seg.get("speaker", "")
        text = seg.get("text", "").strip()
        if speaker:
            lines.append(f"[{speaker}] {text}")
        else:
            lines.append(text)
    return "\n".join(lines)


def _format_json(result: dict) -> str:
    output = []
    for seg in result.get("segments", []):
        output.append({
            "start": seg.get("start", 0),
            "end": seg.get("end", 0),
            "speaker": seg.get("speaker", None),
            "text": seg.get("text", "").strip(),
        })
    return json.dumps(output, ensure_ascii=False, indent=2)


def _format_srt(result: dict) -> str:
    lines = []
    for i, seg in enumerate(result.get("segments", []), 1):
        start = _srt_time(seg.get("start", 0))
        end = _srt_time(seg.get("end", 0))
        speaker = seg.get("speaker", "")
        text = seg.get("text", "").strip()
        if speaker:
            text = f"{speaker}: {text}"
        lines.append(f"{i}\n{start} --> {end}\n{text}\n")
    return "\n".join(lines)


def _format_vtt(result: dict) -> str:
    lines = ["WEBVTT\n"]
    for seg in result.get("segments", []):
        start = _vtt_time(seg.get("start", 0))
        end = _vtt_time(seg.get("end", 0))
        speaker = seg.get("speaker", "")
        text = seg.get("text", "").strip()
        if speaker:
            text = f"{speaker}: {text}"
        lines.append(f"{start} --> {end}\n{text}\n")
    return "\n".join(lines)


def _srt_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _vtt_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"
