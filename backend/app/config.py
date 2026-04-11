"""
Uygulama konfigürasyonu.
Tüm ortam değişkenleri buradan okunur.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Veritabanı
    DATABASE_URL: str = "postgresql+asyncpg://reporter:reporter_pass_2024@localhost:5432/project_reporter"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # MinIO
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "project-documents"
    MINIO_SECURE: bool = False

    # AI Provider API Anahtarları
    ANTHROPIC_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    QWEN_API_KEY: str = ""
    OLLAMA_URL: str = "http://localhost:11434"

    # JWT
    JWT_SECRET: str = "change-this-to-a-very-long-random-secret-key-at-least-32-chars"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 480

    # Uygulama
    APP_ENV: str = "development"
    CONFIDENCE_THRESHOLD: float = 0.80
    MAX_UPLOAD_MB: int = 25
    ENCRYPTION_KEY: str = "change-this-to-32-byte-aes-key!!"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
