"""Gateway API — единая точка входа.

Маршрутизация:
  /auth/*  → auth-service (SMS-авторизация)
  /api/*   → messaging-service (JWT обязателен)
  /health  → живость сервиса
  /metrics → Prometheus
"""

from __future__ import annotations

import logging

import httpx
from fastapi import Depends, FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic_settings import BaseSettings, SettingsConfigDict

from .dependencies import get_current_user
from .observability import RequestIdMiddleware, setup_logging
from .telemetry import MetricsMiddleware

logger = logging.getLogger("gateway")


class Settings(BaseSettings):
    auth_service_host: str = "http://auth-service:8000"
    messaging_service_host: str = "http://messaging-service:8000"
    log_level: str = "INFO"
    sentry_dsn: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
setup_logging(settings.log_level)

app = FastAPI(title="Smart Messenger — Gateway", version="1.0.0")
app.add_middleware(RequestIdMiddleware)
app.add_middleware(MetricsMiddleware)


@app.on_event("startup")
async def startup() -> None:
    if settings.sentry_dsn:
        import sentry_sdk

        sentry_sdk.init(dsn=settings.sentry_dsn, traces_sample_rate=0.1)
        logger.info("Sentry enabled")


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "gateway-api"}


@app.get("/metrics")
async def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


async def _proxy(
    target_base: str, path: str, request: Request, user_id: int | None = None
) -> Response:
    """Проксирует запрос в бэкенд-сервис, прокидывая request-id, токен и user_id."""
    url = f"{target_base.rstrip('/')}/{path}"
    headers = {
        "X-Request-Id": request.state.request_id,
        "Content-Type": request.headers.get("content-type", "application/json"),
    }
    auth = request.headers.get("authorization")
    if auth:
        headers["Authorization"] = auth
    if user_id is not None:
        headers["X-User-Id"] = str(user_id)

    body = await request.body()
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            upstream = await client.request(
                request.method, url, headers=headers, content=body or None
            )
    except httpx.HTTPError as exc:
        logger.warning("upstream error", extra={"upstream": target_base, "error": str(exc)})
        return Response(
            content='{"detail":"Upstream service unavailable"}',
            status_code=502,
            media_type="application/json",
            headers={"X-Request-Id": request.state.request_id},
        )

    media_type = upstream.headers.get("content-type", "application/json").split(";")[0]
    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        media_type=media_type,
        headers={"X-Request-Id": request.state.request_id},
    )


@app.api_route("/auth/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def auth_proxy(path: str, request: Request) -> Response:
    return await _proxy(settings.auth_service_host, f"auth/{path}", request)


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def api_proxy(
    path: str, request: Request, _user_id: int = Depends(get_current_user)
) -> Response:
    return await _proxy(
        settings.messaging_service_host, f"api/{path}", request, user_id=_user_id
    )
