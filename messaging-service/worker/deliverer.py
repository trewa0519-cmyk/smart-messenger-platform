"""Celery-задача доставки сообщений в Redis pub/sub.

Отдельный процесс (worker) разгружает API-сервер: тяжёлые паблиши
(медиа, большие сообщения, рассылки) уходят в фоновый поток.

Запуск воркера:  celery -A app.celery_app:celery_app worker
"""

from __future__ import annotations

import json
import logging
from typing import Any

from app.celery_app import celery_app
from app.services.redis_store import get_redis_pool

logger = logging.getLogger("worker.deliverer")


@celery_app.task(
    name="messaging.deliver_message",
    bind=True,
    max_retries=3,
    default_retry_delay=2,
)
def deliver_message(self, chat_id: int, event: dict[str, Any]) -> str:
    """Публикует событие в канал чата. При ошибке Redis — ретрай."""
    import asyncio

    async def _publish() -> None:
        redis = await get_redis_pool()
        await redis.publish(f"chat:{chat_id}", json.dumps(event, ensure_ascii=False))

    try:
        asyncio.run(_publish())
        logger.info("delivered event to chat %s", chat_id)
        return "ok"
    except Exception as exc:  # noqa: BLE001
        logger.warning("delivery failed for chat %s: %s", chat_id, exc)
        raise self.retry(exc=exc) from exc
