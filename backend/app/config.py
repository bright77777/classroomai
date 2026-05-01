"""Application settings loaded from environment via pydantic-settings."""
from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://classroomai:classroomai_dev@localhost:5432/classroomai_db"
    DATABASE_SYNC_URL: str = "postgresql://classroomai:classroomai_dev@localhost:5432/classroomai_db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Security
    SECRET_KEY: str = "changeme-generate-with-openssl-rand-hex-32"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Cameras
    CAMERA_RECONNECT_INTERVAL_SECONDS: int = 5
    CAMERA_MAX_RETRIES: int = 10
    DEFAULT_FPS_TARGET: int = 4

    # Vision pipeline
    FACE_DETECTION_CONFIDENCE: float = 0.5
    FACE_TRACKING_CONFIDENCE: float = 0.5
    EMBEDDING_SIMILARITY_THRESHOLD: float = 0.75
    MAX_FACES_PER_FRAME: int = 40

    # Alerts
    FATIGUE_ALERT_THRESHOLD: float = 0.75
    FATIGUE_ALERT_CONSECUTIVE_WINDOWS: int = 3

    # Camera password encryption
    CAMERA_PASSWORD_ENCRYPTION_KEY: str = "changeme-generate-with-openssl-rand-hex-32"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 1

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
