"""Pydantic-схемы запросов/ответов auth-service."""

from __future__ import annotations

import re

from pydantic import BaseModel, Field, field_validator

PHONE_RE = re.compile(r"^\+?\d{7,15}$")


class RegisterRequest(BaseModel):
    """Тело запроса /send-code."""

    phone: str

    @field_validator("phone")
    @classmethod
    def _validate_phone(cls, value: str) -> str:
        value = value.strip()
        if not PHONE_RE.match(value):
            raise ValueError("Номер должен содержать 7–15 цифр, допускается «+»")
        return value


class VerifyRequest(BaseModel):
    """Тело запроса /verify-code."""

    phone: str
    code: str = Field(min_length=6, max_length=6)


class TokenResponse(BaseModel):
    """Ответ с JWT-токеном."""

    access_token: str
    token_type: str = "bearer"
