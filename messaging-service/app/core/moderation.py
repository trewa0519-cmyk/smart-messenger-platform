"""Нейро-модерация: запрос к ml-backend (TextCNN) перед отправкой."""

from __future__ import annotations

import logging

import httpx

from ..config import settings

logger = logging.getLogger("messaging.moderation")


class ModerationClient:
    """Проверяет текст на токсичность через ml-backend.

    Если ml-backend недоступен или модерация отключена — пропускаем
    (fail-open), чтобы не ронять чат из-за ML.
    """

    def __init__(self) -> None:
        self.base_url = settings.ml_service_host

    async def check(self, text: str) -> tuple[bool, float]:
        """Возвращает (токсично ли, уверенность 0..1)."""
        if not settings.moderation_enabled or not text.strip():
            return False, 0.0

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(
                    f"{self.base_url}/classify", json={"text": text}
                )
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError:
            logger.warning("ml-backend unavailable, moderation skipped")
            return False, 0.0

        return bool(data.get("label") == "toxic"), float(data.get("confidence", 0.0))
