"""CRUD-операции: чаты, сообщения, прочтения, участники."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from .db import SessionLocal
from .models import Chat, ChatMember, ChatReadState, Message


# ---------- сериализация ----------

def serialize_message(message: Message) -> dict[str, Any]:
    return {
        "id": message.id,
        "chat_id": message.chat_id,
        "sender_id": message.sender_id,
        "text": message.text,
        "media_url": message.media_url,
        "read_by": message.read_by or [],
        "created_at": message.created_at.isoformat() if message.created_at else None,
    }


# ---------- чаты ----------

async def create_chat(name: str, owner_id: int, member_ids: list[int]) -> dict[str, Any]:
    async with SessionLocal() as session:
        chat = Chat(name=name, created_by=owner_id)
        session.add(chat)
        await session.flush()  # получить chat.id

        # Владелец + указанные участники (уникальность, без дублей)
        all_members = {owner_id, *member_ids}
        for user_id in all_members:
            session.add(ChatMember(chat_id=chat.id, user_id=user_id))
        await session.commit()

        return {"id": chat.id, "name": chat.name, "member_ids": sorted(all_members)}


async def get_chat_member_ids(chat_id: int) -> list[int]:
    async with SessionLocal() as session:
        result = await session.execute(
            select(ChatMember.user_id).where(ChatMember.chat_id == chat_id)
        )
        return [row[0] for row in result]


async def is_member(chat_id: int, user_id: int) -> bool:
    async with SessionLocal() as session:
        result = await session.execute(
            select(ChatMember.id).where(
                ChatMember.chat_id == chat_id, ChatMember.user_id == user_id
            )
        )
        return result.scalar_one_or_none() is not None


async def list_user_chats(user_id: int) -> list[dict[str, Any]]:
    """Список чатов пользователя + количество непрочитанных."""
    async with SessionLocal() as session:
        # чаты, где пользователь участник
        chat_ids_result = await session.execute(
            select(ChatMember.chat_id).where(ChatMember.user_id == user_id)
        )
        chat_ids = [row[0] for row in chat_ids_result]
        if not chat_ids:
            return []

        chats_result = await session.execute(
            select(Chat).where(Chat.id.in_(chat_ids)).order_by(Chat.created_at.desc())
        )
        chats = chats_result.scalars().all()

        result = []
        for chat in chats:
            result.append(await _chat_with_unread(session, chat, user_id))
        return result


async def _chat_with_unread(session, chat: Chat, user_id: int) -> dict[str, Any]:
    read_state = (
        await session.execute(
            select(ChatReadState.last_read_message_id).where(
                ChatReadState.chat_id == chat.id,
                ChatReadState.user_id == user_id,
            )
        )
    ).scalar_one_or_none()

    last_read = read_state or 0
    unread = (
        await session.execute(
            select(func.count(Message.id)).where(
                Message.chat_id == chat.id,
                Message.id > last_read,
                Message.sender_id != user_id,
            )
        )
    ).scalar_one()

    return {
        "id": chat.id,
        "name": chat.name,
        "created_at": chat.created_at.isoformat() if chat.created_at else None,
        "unread": unread,
    }


# ---------- сообщения ----------

async def send_message(
    chat_id: int, sender_id: int, text: str = "", media_url: str | None = None
) -> dict[str, Any]:
    async with SessionLocal() as session:
        message = Message(chat_id=chat_id, sender_id=sender_id, text=text, media_url=media_url)
        session.add(message)
        await session.commit()
        await session.refresh(message)
        return serialize_message(message)


async def get_messages(
    chat_id: int, limit: int = 50, before_id: int | None = None
) -> list[dict[str, Any]]:
    async with SessionLocal() as session:
        stmt = (
            select(Message)
            .where(Message.chat_id == chat_id)
            .order_by(Message.id.desc())
            .limit(limit)
        )
        if before_id is not None:
            stmt = stmt.where(Message.id < before_id)
        result = await session.execute(stmt)
        messages = list(result.scalars().all())
        messages.reverse()  # по возрастанию id для хронологии
        return [serialize_message(m) for m in messages]


# ---------- прочтения (read receipts) ----------

async def mark_chat_read(chat_id: int, user_id: int) -> int:
    """Отмечает чат прочитанным. Возвращает число «новых» прочитанных."""
    async with SessionLocal() as session:
        max_id = (
            await session.execute(
                select(func.max(Message.id)).where(Message.chat_id == chat_id)
            )
        ).scalar_one()

        read_state = (
            await session.execute(
                select(ChatReadState).where(
                    ChatReadState.chat_id == chat_id,
                    ChatReadState.user_id == user_id,
                )
            )
        ).scalar_one_or_none()

        if read_state is None:
            read_state = ChatReadState(
                chat_id=chat_id, user_id=user_id, last_read_message_id=max_id or 0
            )
            session.add(read_state)
        else:
            read_state.last_read_message_id = max_id or 0

        try:
            await session.commit()
        except IntegrityError:
            await session.rollback()

        # отметить read_by у сообщений
        if max_id:
            result = await session.execute(
                select(Message).where(
                    Message.chat_id == chat_id, Message.sender_id != user_id
                )
            )
            for message in result.scalars().all():
                if user_id not in (message.read_by or []):
                    message.read_by = [*(message.read_by or []), user_id]
            await session.commit()

        return max_id or 0
