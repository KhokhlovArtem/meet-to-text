from minio import Minio

from api.app.config import settings


def get_minio_client() -> Minio:
    return Minio(
        endpoint=settings.minio_endpoint,
        access_key=settings.minio_access_key,
        secret_key=settings.minio_secret_key,
        secure=False,
    )


def ensure_bucket():
    client = get_minio_client()
    bucket = settings.minio_bucket
    if not client.bucket_exists(bucket):
        client.make_bucket(bucket)


def upload_video(task_id: str, filename: str, file: bytes, length: int):
    ensure_bucket()
    client = get_minio_client()
    object_name = f"{task_id}/video/{filename}"
    client.put_object(
        bucket_name=settings.minio_bucket,
        object_name=object_name,
        data=file,
        length=length,
        content_type="video/mp4",
    )
    return object_name


def upload_result(task_id: str, filename: str, content: str):
    client = get_minio_client()
    object_name = f"{task_id}/result/{filename}"
    client.put_object(
        bucket_name=settings.minio_bucket,
        object_name=object_name,
        data=content.encode("utf-8"),
        length=len(content),
        content_type="text/plain",
    )
    return object_name


def get_result_url(task_id: str, filename: str) -> str:
    return f"/api/result/{task_id}/{filename}"


def download_result(task_id: str, filename: str) -> bytes:
    client = get_minio_client()
    object_name = f"{task_id}/result/{filename}"
    response = client.get_object(settings.minio_bucket, object_name)
    data = response.read()
    response.close()
    response.release_conn()
    return data


def result_exists(task_id: str, filename: str) -> bool:
    client = get_minio_client()
    object_name = f"{task_id}/result/{filename}"
    try:
        client.stat_object(settings.minio_bucket, object_name)
        return True
    except Exception:
        return False
