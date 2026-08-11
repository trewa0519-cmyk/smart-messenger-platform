"""Тесты JWT-проверки gateway."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi import HTTPException

from app.dependencies import get_current_user


class _FakeCredentials:
    """Имитирует HTTPAuthorizationCredentials."""

    def __init__(self, token: str) -> None:
        self.credentials = token


def _make_token(sub: str, secret: str, expires: bool = True) -> str:
    payload: dict = {"sub": sub}
    if expires:
        payload["exp"] = datetime.now(timezone.utc) + timedelta(hours=1)
    return jwt.encode(payload, secret, algorithm="HS256")


def test_missing_credentials_raises_401() -> None:
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(None)
    assert exc_info.value.status_code == 401


def test_valid_token_returns_user_id(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET", "test-secret")
    token = _make_token("42", "test-secret")
    assert get_current_user(_FakeCredentials(token)) == 42


def test_expired_token_raises_401(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET", "test-secret")
    payload = {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(hours=1)}
    token = jwt.encode(payload, "test-secret", algorithm="HS256")
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(_FakeCredentials(token))
    assert exc_info.value.status_code == 401


def test_wrong_secret_raises_401(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET", "real-secret")
    token = _make_token("7", "another-secret")
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(_FakeCredentials(token))
    assert exc_info.value.status_code == 401
