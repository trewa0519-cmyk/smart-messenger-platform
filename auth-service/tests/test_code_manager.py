"""Тесты VerificationCodeManager на фейковом Redis."""

from __future__ import annotations

import time

import fakeredis.aioredis
import pytest

from app.services.code_manager import VerificationCodeManager


@pytest.fixture
async def redis():
    r = fakeredis.aioredis.FakeRedis(decode_responses=True)
    yield r
    await r.aclose()


@pytest.mark.asyncio
async def test_full_verify_flow(redis) -> None:
    mgr = VerificationCodeManager(redis)
    code = mgr.generate_code()

    assert len(code) == 6
    assert code.isdigit()

    await mgr.set_phone_verification("+70000000001", code)

    # правильный код → True
    assert await mgr.verify_code("+70000000001", code) is True
    # код одноразовый → второй раз False
    assert await mgr.verify_code("+70000000001", code) is False


@pytest.mark.asyncio
async def test_wrong_code_returns_false(redis) -> None:
    mgr = VerificationCodeManager(redis)
    await mgr.set_phone_verification("+70000000002", "111111")
    assert await mgr.verify_code("+70000000002", "000000") is False


@pytest.mark.asyncio
async def test_verify_for_unknown_phone_returns_false(redis) -> None:
    mgr = VerificationCodeManager(redis)
    assert await mgr.verify_code("+79999999999", "123456") is False


@pytest.mark.asyncio
async def test_can_resend_respects_cooldown(redis) -> None:
    mgr = VerificationCodeManager(redis)
    # Никогда не отправляли → можно
    assert await mgr.can_resend("+70000000003") is True

    await mgr.set_phone_verification("+70000000003", "222222")
    # Сразу после отправки → нельзя
    assert await mgr.can_resend("+70000000003") is False


@pytest.mark.asyncio
async def test_rate_limiter_allows_and_blocks(redis) -> None:
    from app.services.rate_limiter import SlidingWindowRateLimiter

    limiter = SlidingWindowRateLimiter(redis)
    for _ in range(3):
        assert await limiter.allow("user:1", limit=3) is True
    assert await limiter.allow("user:1", limit=3) is False
