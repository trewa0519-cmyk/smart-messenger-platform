"""Messaging Service — чаты в реальном времени.

- WebSocket `/ws/{user_id}` для сообщений, «печатает…», прочтений
- REST API под префиксом `/api`
- Доставка через Redis pub/sub + фоновый слушатель
- Нейро-модерация (ml-backend) и сжатие медиа
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections import defaultdict
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from uuid import uuid4

import jwt
from fastapi import (
    FastAPI,
    File,
    HTTPException,
    Request,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import crud
from .config import settings
from .core import message_bus
from .core.media_handler import process_upload
from .core.moderation import ModerationClient
from .core.typing_status import TypingManager
from .db import init_db
from .services.redis_store import close_redis, get_redis_pool

logger = logging.getLogger("messaging")

MEDIA_DIR = Path(__file__).resolve().parents[1] / "media"
MEDIA_DIR.mkdir(exist_ok=True)


# ==================== WebSocket-менеджер ====================

class ConnectionManager:
    """Держит открытые сокеты по user_id и рассылает события."""

    def __init__(self) -> None:
        self._connections: dict[int, set[WebSocket]] = defaultdict(set)
        self.bg_task: asyncio.Task | None = None

    async def connect(self, user_id: int, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[user_id].add(websocket)

    def disconnect(self, user_id: int, websocket: WebSocket) -> None:
        sockets = self._connections.get(user_id)
        if sockets:
            sockets.discard(websocket)
            if not sockets:
                self._connections.pop(user_id, None)

    async def send_to_user(self, user_id: int, data: dict[str, Any]) -> None:
        for websocket in list(self._connections.get(user_id, ())):
            try:
                await websocket.send_json(data)
            except Exception:  # noqa: BLE001
                self.disconnect(user_id, websocket)

    async def broadcast_to_chat(self, chat_id: int, data: dict[str, Any]) -> None:
        for member_id in await crud.get_chat_member_ids(chat_id):
            await self.send_to_user(member_id, data)


manager = ConnectionManager()
typing_manager: TypingManager | None = None
moderation = ModerationClient()


# ==================== lifespan ====================

@asynccontextmanager
async def lifespan(_: FastAPI):
    global typing_manager
    await init_db()
    MEDIA_DIR.mkdir(exist_ok=True)
    redis = await get_redis_pool()
    typing_manager = TypingManager(redis)
    typing_manager.start_cleanup_loop()
    manager.bg_task = asyncio.create_task(_redis_listener())
    logger.info("messaging-service started")
    yield
    typing_manager.stop_cleanup_loop()
    if manager.bg_task:
        manager.bg_task.cancel()
    await close_redis()


async def _redis_listener() -> None:
    """Фоновая задача: события из каналов чатов → WebSocket участникам."""
    try:
        async for chat_id, payload in message_bus.iter_events():
            await manager.broadcast_to_chat(chat_id, payload)
    except asyncio.CancelledError:
        pass
    except Exception:  # noqa: BLE001
        logger.exception("redis listener crashed")


app = FastAPI(title="Messaging Service", version="1.0.0", lifespan=lifespan)
app.mount("/media", StaticFiles(directory=MEDIA_DIR), name="media")


# ==================== схемы ====================

class ChatCreate(BaseModel):
    name: str = Field(default="", max_length=120)
    member_ids: list[int] = Field(default_factory=list)


class MessageCreate(BaseModel):
    text: str = Field(default="", max_length=4000)


# ==================== утилиты ====================

def _current_user(request: Request) -> int:
    """user_id прокидывается gateway из JWT (см. X-User-Id)."""
    header = request.headers.get("X-User-Id")
    if not header:
        raise HTTPException(status_code=401, detail="Missing X-User-Id")
    try:
        return int(header)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Bad X-User-Id") from exc


async def _ensure_member(chat_id: int, user_id: int) -> None:
    if not await crud.is_member(chat_id, user_id):
        raise HTTPException(status_code=403, detail="Not a chat member")


# ==================== REST API ====================

@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "messaging-service"}


@app.post("/api/chats")
async def create_chat(req: ChatCreate, request: Request) -> dict:
    user_id = _current_user(request)
    return await crud.create_chat(req.name, user_id, req.member_ids)


@app.get("/api/chats")
async def list_chats(request: Request) -> list[dict]:
    user_id = _current_user(request)
    return await crud.list_user_chats(user_id)


@app.get("/api/chats/{chat_id}/messages")
async def get_messages(
    chat_id: int, request: Request, limit: int = 50, before_id: int | None = None
) -> list[dict]:
    user_id = _current_user(request)
    await _ensure_member(chat_id, user_id)
    limit = max(1, min(limit, 200))
    return await crud.get_messages(chat_id, limit=limit, before_id=before_id)


@app.post("/api/chats/{chat_id}/messages")
async def send_text_message(chat_id: int, req: MessageCreate, request: Request) -> dict:
    user_id = _current_user(request)
    await _ensure_member(chat_id, user_id)

    if req.text.strip():
        toxic, confidence = await moderation.check(req.text)
        if toxic and confidence >= settings.moderation_threshold:
            raise HTTPException(
                status_code=400, detail="Сообщение отклонено нейро-модерацией"
            )

    message = await crud.send_message(chat_id, user_id, text=req.text.strip())
    await message_bus.publish(
        chat_id, {"type": "message", "chat_id": chat_id, "message": message}
    )
    return message


@app.post("/api/chats/{chat_id}/files")
async def upload_image(
    chat_id: int, request: Request, file: UploadFile = File(...)  # noqa: B008
) -> dict:
    user_id = _current_user(request)
    await _ensure_member(chat_id, user_id)

    content = await file.read()
    if len(content) > settings.media_max_bytes:
        raise HTTPException(status_code=413, detail="File too large (max 10 MB)")

    try:
        processed = process_upload(content)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail="Invalid image") from exc

    filename = f"{uuid4().hex}.{processed['format'].lower()}"
    (MEDIA_DIR / filename).write_bytes(processed["bytes"])

    message = await crud.send_message(
        chat_id, user_id, text="[изображение]", media_url=f"/media/{filename}"
    )
    await message_bus.publish(
        chat_id, {"type": "message", "chat_id": chat_id, "message": message}
    )
    return message


@app.post("/api/chats/{chat_id}/read")
async def mark_read(chat_id: int, request: Request) -> dict:
    user_id = _current_user(request)
    await _ensure_member(chat_id, user_id)
    await crud.mark_chat_read(chat_id, user_id)
    await message_bus.publish(
        chat_id, {"type": "read", "chat_id": chat_id, "user_id": user_id}
    )
    return {"status": "read"}


@app.post("/api/chats/{chat_id}/typing")
async def typing_notify(chat_id: int, request: Request) -> dict:
    user_id = _current_user(request)
    await _ensure_member(chat_id, user_id)
    assert typing_manager is not None
    await typing_manager.register_keystroke(user_id, chat_id)
    await message_bus.publish(
        chat_id, {"type": "typing", "chat_id": chat_id, "user_id": user_id}
    )
    return {"status": "typing"}


# ==================== WebSocket ====================

@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: int, token: str = ""):
    # Аутентификация по токену из query string (?token=...)
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
        if int(payload["sub"]) != user_id:
            await websocket.close(code=4401)
            return
    except Exception:  # noqa: BLE001
        await websocket.close(code=4401)
        return

    await manager.connect(user_id, websocket)
    logger.info("user %s connected", user_id)
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                continue
            await _handle_client_event(user_id, data)
    except WebSocketDisconnect:
        manager.disconnect(user_id, websocket)
        logger.info("user %s disconnected", user_id)


async def _handle_client_event(user_id: int, data: dict[str, Any]) -> None:
    event_type = data.get("type")
    chat_id = int(data.get("chat_id", 0))

    if not await crud.is_member(chat_id, user_id):
        await manager.send_to_user(
            user_id, {"type": "error", "detail": "Not a chat member"}
        )
        return

    if event_type == "message":
        text = str(data.get("text", ""))[:4000]
        if text.strip():
            toxic, confidence = await moderation.check(text)
            if toxic and confidence >= settings.moderation_threshold:
                await manager.send_to_user(
                    user_id,
                    {"type": "error", "detail": "Сообщение отклонено модерацией"},
                )
                return
            message = await crud.send_message(chat_id, user_id, text=text.strip())
            await message_bus.publish(
                chat_id, {"type": "message", "chat_id": chat_id, "message": message}
            )

    elif event_type == "typing":
        assert typing_manager is not None
        await typing_manager.register_keystroke(user_id, chat_id)
        await message_bus.publish(
            chat_id, {"type": "typing", "chat_id": chat_id, "user_id": user_id}
        )

    elif event_type == "read":
        await crud.mark_chat_read(chat_id, user_id)
        await message_bus.publish(
            chat_id, {"type": "read", "chat_id": chat_id, "user_id": user_id}
        )
