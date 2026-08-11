"""Инициализация БД messaging-service (идемпотентно).

Запуск:  python scripts/init_db.py
В CI/docker это делает Alembic:  alembic upgrade head
"""

from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db import init_db  # noqa: E402

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("init_db")


async def main() -> None:
    logger.info("Applying migrations...")
    await init_db()
    logger.info("Database is ready.")


if __name__ == "__main__":
    asyncio.run(main())
