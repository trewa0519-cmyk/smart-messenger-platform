"""Rate limiter на основе sorted-set в Redis (скользящее окно)."""

from __future__ import annotations

import time

from ..config import settings


class SlidingWindowRateLimiter:
    """Ограничивает число запросов за окно (по умолчанию 1 час).

    Пример: лимит SMS-кодов на номер/IP — защита от флуда.
    """

    WINDOW_SECONDS = 3600

    def __init__(self, redis) -> None:
        self.redis = redis

    async def allow(self, key: str, limit: int | None = None) -> bool:
        limit = limit if limit is not None else settings.sms_max_requests_per_hour
        now = time.time()
        zkey = f"rl:{key}"

        pipe = self.redis.pipeline()
        pipe.zremrangebyscore(zkey, 0, now - self.WINDOW_SECONDS)
        pipe.zadd(zkey, {f"{now}:{key}": now})
        pipe.zcard(zkey)
        pipe.expire(zkey, self.WINDOW_SECONDS)
        _, _, count, _ = await pipe.execute()

        return count <= limit
