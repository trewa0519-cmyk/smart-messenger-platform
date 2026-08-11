"""Отправка SMS через API агрегатора (или mock-режим для разработки)."""

from __future__ import annotations

import logging

import httpx

from ..config import settings

logger = logging.getLogger("auth.sms")


class SMSProvider:
    """Обёртка над SMS-агрегатором.

    В mock-режиме код просто пишется в лог — удобно для разработки и тестов.
    """

    async def send_code(self, phone_e164: str, text: str) -> bool:
        if settings.sms_mock_mode:
            logger.warning("MOCK SMS -> %s: %s", phone_e164, text)
            return True

        if not settings.sms_api_url or not settings.sms_api_key:
            logger.error("SMS provider is not configured (sms_api_url/api_key)")
            return False

        headers = {"Authorization": f"Bearer {settings.sms_api_key}"}
        payload = {
            "to": phone_e164,
            "text": text,
            "sender": settings.sms_sender_name,
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    settings.sms_api_url, json=payload, headers=headers
                )
                return resp.status_code == 200
        except httpx.HTTPError:
            logger.exception("SMS send failed")
            return False
