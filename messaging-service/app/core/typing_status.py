"""Статус «Печатает…»: асинхронный Redis-менеджер с TTL."""

from __future__ import annotations

import asyncio
import logging

from ..config import settings

logger = logging.getLogger("messaging.typing")


class TypingManager:
    """Регистрирует нажатия клавиш и показывает, кто сейчас печатает.

    Каждое нажатие продлевает TTL ключа `typing:{chat_id}:{user_id}`.
    Фоновый цикл чистит «зависшие» ключи.
    """

    def __init__(self, redis) -> None:
        self.redis = redis
        self._cleanup_task: asyncio.Task | None = None

    async def register_keystroke(self, user_id: int, chat_id: int) -> None:
        key = f"typing:{chat_id}:{user_id}"
        await self.redis.setex(key, settings.typing_timeout_seconds, "1")

    async def is_typing(self, user_id: int, chat_id: int) -> bool:
        return await self.redis.exists(f"typing:{chat_id}:{user_id}") == 1

    async def typing_users(self, chat_id: int) -> list[int]:
        keys = await self.redis.keys(f"typing:{chat_id}:*")
        return [int(k.rsplit(":", 1)[1]) for k in keys]

    def start_cleanup_loop(self) -> None:
        """Фоновый мусорщик: раз в секунду удаляет протухшие ключи."""
        if self._cleanup_task is None or self._cleanup_task.done():

            async def _loop() -> None:
                while True:
                    try:
                        keys = await self.redis.keys("typing:*")
                        for key in keys:
                            if await self.redis.ttl(key) == -1:
                                await self.redis.delete(key)
                    except Exception:  # noqa: BLE001
                        logger.warning("typing cleanup failed", exc_info=True)
                    await asyncio.sleep(1)

            self._cleanup_task = asyncio.create_task(_loop())

    def stop_cleanup_loop(self) -> None:
        if self._cleanup_task and not self._cleanup_task.done():
            self._cleanup_task.cancel()
            self._cleanup_task = None
