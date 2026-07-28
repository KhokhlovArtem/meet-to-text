from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    redis_url: str = "redis://redis:6379/0"
    minio_endpoint: str = "minio:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "meet-to-text"
    whisper_model: str = "base"
    hf_token: str = ""

    class Config:
        env_file = ".env"


settings = Settings()
