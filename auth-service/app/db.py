"""Доступ к PostgreSQL: таблица users + UPSERT по номеру телефона."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import String, func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from .config import settings


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    phone: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), nullable=False
    )


engine = create_async_engine(settings.database_url, echo=False, pool_pre_ping=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def init_db() -> None:
    """Создаёт таблицы, если их нет. Идемпотентно."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def create_or_get_user(phone: str) -> int:
    """Возвращает id существующего пользователя или создаёт нового."""
    async with SessionLocal() as session:
        result = await session.execute(select(User).where(User.phone == phone))
        user = result.scalar_one_or_none()
        if user is not None:
            return user.id

        user = User(phone=phone)
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user.id
