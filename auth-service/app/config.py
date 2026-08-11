"""Конфигурация auth-service через переменные окружения (.env)."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    redis_url: str = "redis://redis:6379"
    database_url: str = "postgresql+asyncpg://user:password@postgres:5432/messenger"

    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440

    sms_api_url: str = ""
    sms_api_key: str = ""
    sms_sender_name: str = "MyApp"
    sms_mock_mode: bool = True  # true → код только в логах, без реальной SMS
    sms_code_ttl_seconds: int = 300
    sms_resend_cooldown_seconds: int = 60
    sms_max_requests_per_hour: int = 10

    log_level: str = "INFO"
    sentry_dsn: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
