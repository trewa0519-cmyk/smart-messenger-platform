"""Конфигурация messaging-service через переменные окружения (.env)."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    redis_url: str = "redis://redis:6379"
    database_url: str = "postgresql+asyncpg://user:password@postgres:5432/messenger"

    ml_service_host: str = "http://ml-backend:8000"
    moderation_enabled: bool = True
    moderation_threshold: float = 0.80

    media_max_bytes: int = 10 * 1024 * 1024  # 10 МБ
    typing_timeout_seconds: int = 3

    log_level: str = "INFO"
    sentry_dsn: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
