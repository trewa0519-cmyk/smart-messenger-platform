"""Логика генерации, хранения и проверки одноразовых SMS-кодов.

Коды хранятся в Redis с TTL; после успешной проверки код удаляется
(одноразовое использование).
"""

from __future__ import annotations

import random
import secrets
import time

from ..config import settings


class VerificationCodeManager:
    def __init__(self, redis) -> None:
        self.redis = redis

    def generate_code(self) -> str:
        """6-значный код подтверждения."""
        return f"{random.randint(100000, 999999)}"

    async def set_phone_verification(self, phone: str, code: str) -> None:
        """Сохраняет код (TTL) и timestamp cooldown повторной отправки."""
        pipe = self.redis.pipeline()
        pipe.set(f"verify:{phone}", code, ex=settings.sms_code_ttl_seconds)
        pipe.set(
            f"cooldown:{phone}",
            int(time.time()),
            ex=settings.sms_resend_cooldown_seconds,
        )
        await pipe.execute()

    async def verify_code(self, phone: str, user_input: str) -> bool:
        """Проверяет код. При успехе — удаляет (одноразовый)."""
        stored = await self.redis.get(f"verify:{phone}")
        if not stored:
            return False

        valid = secrets.compare_digest(str(stored), str(user_input))
        if valid:
            await self.redis.delete(f"verify:{phone}")
        return valid

    async def can_resend(self, phone: str) -> bool:
        """Можно ли повторно отправить код (прошёл ли cooldown)."""
        last_try = await self.redis.get(f"cooldown:{phone}")
        if not last_try:
            return True
        return (time.time() - float(last_try)) > settings.sms_resend_cooldown_seconds
