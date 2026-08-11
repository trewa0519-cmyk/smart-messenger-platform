"""Тесты медиа-обработчика и typing-менеджера."""

from __future__ import annotations

import io

import fakeredis.aioredis
import pytest
from PIL import Image

from app.core.media_handler import process_upload
from app.core.typing_status import TypingManager


def _png_bytes(size: tuple[int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, (255, 0, 0)).save(buf, format="PNG")
    return buf.getvalue()


def test_simple_image_becomes_png() -> None:
    result = process_upload(_png_bytes((100, 100)))
    assert result["format"] == "PNG"
    assert result["width"] == 100
    assert result["height"] == 100
    # EXIF отсутствует — итоговые байты чистые
    img = Image.open(io.BytesIO(result["bytes"]))
    assert img.getexif() == {}


def test_big_image_compressed_to_webp() -> None:
    result = process_upload(_png_bytes((4000, 4000)))
    assert result["format"] == "WEBP"


@pytest.mark.asyncio
async def test_typing_manager_ttl() -> None:
    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    mgr = TypingManager(redis)
    await mgr.register_keystroke(user_id=1, chat_id=10)
    assert await mgr.is_typing(1, 10) is True
    assert await mgr.is_typing(2, 10) is False
    typing_users = await mgr.typing_users(10)
    assert typing_users == [1]
    await redis.aclose()
