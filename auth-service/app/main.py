"""Auth Service — вход по номеру телефона через SMS-код.

Эндпоинты:
  POST /auth/send-code   — отправить код (202)
  POST /auth/verify-code — проверить код, выдать JWT
  GET  /health           — живость сервиса
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import jwt
import phonenumbers
from fastapi import FastAPI, HTTPException, Request

from .config import settings
from .db import create_or_get_user, init_db
from .schemas import RegisterRequest, TokenResponse, VerifyRequest
from .services.code_manager import VerificationCodeManager
from .services.rate_limiter import SlidingWindowRateLimiter
from .services.redis_store import close_redis, get_redis_pool
from .services.sms_provider import SMSProvider

logger = logging.getLogger("auth")

app = FastAPI(title="Auth Service", version="1.0.0")

code_mgr: VerificationCodeManager | None = None
sms_sender: SMSProvider | None = None
rate_limiter: SlidingWindowRateLimiter | None = None


@app.on_event("startup")
async def startup() -> None:
    global code_mgr, sms_sender, rate_limiter
    redis = await get_redis_pool()
    code_mgr = VerificationCodeManager(redis)
    sms_sender = SMSProvider()
    rate_limiter = SlidingWindowRateLimiter(redis)
    await init_db()
    if settings.sentry_dsn:
        import sentry_sdk

        sentry_sdk.init(dsn=settings.sentry_dsn, traces_sample_rate=0.1)
    logger.info("auth-service started")


@app.on_event("shutdown")
async def shutdown() -> None:
    await close_redis()


def _to_e164(phone: str) -> str:
    """Нормализует номер в международный формат E.164."""
    try:
        parsed = phonenumbers.parse(phone, None)
        return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    except phonenumbers.NumberParseException as exc:
        raise HTTPException(status_code=400, detail="Invalid phone number") from exc


@app.post("/auth/send-code", status_code=202)
async def send_code(req: RegisterRequest, request: Request) -> dict:
    phone = _to_e164(req.phone)

    # Защита от флуда: лимит на час по паре «IP + номер»
    assert rate_limiter is not None and code_mgr is not None and sms_sender is not None
    if not await rate_limiter.allow(f"{request.client.host}:{phone}"):
        raise HTTPException(status_code=429, detail="Too many requests, try later")
    if not await code_mgr.can_resend(phone):
        raise HTTPException(status_code=429, detail="Try again later")

    code = code_mgr.generate_code()
    sent = await sms_sender.send_code(phone, f"Код подтверждения: {code}")
    if not sent:
        raise HTTPException(status_code=503, detail="SMS service unavailable")

    await code_mgr.set_phone_verification(phone, code)
    logger.info("code sent", extra={"phone": phone})
    return {"detail": "Sent"}


@app.post("/auth/verify-code", response_model=TokenResponse)
async def verify_code(req: VerifyRequest) -> TokenResponse:
    phone = _to_e164(req.phone)

    assert code_mgr is not None
    if not await code_mgr.verify_code(phone, req.code):
        raise HTTPException(status_code=400, detail="Invalid or expired code")

    user_id = await create_or_get_user(phone)

    token = jwt.encode(
        {
            "sub": str(user_id),
            "exp": datetime.now(timezone.utc)
            + timedelta(minutes=settings.access_token_expire_minutes),
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    return TokenResponse(access_token=token)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "auth-service"}
