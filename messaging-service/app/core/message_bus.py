"""Redis Pub/Sub: шина событий чатов.

Каждый чат — канал `chat:{id}`. Сервис публикует события
(новое сообщение, typing, прочтение), а фоновый слушатель
раздаёт их по WebSocket-подключениям участников.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from ..config import settings
from ..services.redis_store import get_redis_pool

logger = logging.getLogger("messaging.bus")


def channel(chat_id: int) -> str:
    return f"chat:{chat_id}"


async def publish(chat_id: int, event: dict[str, Any]) -> None:
    """Публикует событие в канал чата."""
    redis = await get_redis_pool()
    try:
        await redis.publish(channel(chat_id), json.dumps(event, ensure_ascii=False))
    except Exception:  # noqa: BLE001
        logger.exception("publish failed for chat=%s", chat_id)


async def iter_events():
    """Генератор событий из всех каналов чатов (для фонового слушателя)."""
    redis = await get_redis_pool()
    pubsub = redis.pubsub()
    await pubsub.psubscribe("chat:*")
    try:
        async for message in pubsub.listen():
            if message["type"] != "pmessage":
                continue
            channel_name: str = message["channel"]
            chat_id = int(channel_name.split(":", 1)[1])
            try:
                payload = json.loads(message["data"])
            except json.JSONDecodeError:
                logger.warning("bad event on %s", channel_name)
                continue
            yield chat_id, payload
    finally:
        await pubsub.unsubscribe("chat:*")
        await pubsub.aclose()
