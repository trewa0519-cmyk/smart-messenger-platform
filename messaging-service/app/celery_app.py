"""Celery-приложение: брокер и бэкенд — Redis."""

from __future__ import annotations

from celery import Celery

from .config import settings

celery_app = Celery(
    "messaging",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["worker.deliverer"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_time_limit=120,
)
