from __future__ import annotations
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from ..db.models import User, BannedUser, Conversation

async def get_or_create_user(session: AsyncSession, tg_id: int, username: str | None = None, full_name: str | None = None) -> User:
    u = (await session.execute(select(User).where(User.tg_id == tg_id))).scalars().first()
    if not u:
        u = User(tg_id=tg_id, username=username, full_name=full_name)
        session.add(u)
        await session.flush()
    else:
        if username: u.username = username
        if full_name: u.full_name = full_name
    u.last_seen_at = datetime.now(timezone.utc)
    return u

async def ensure_conversation(session: AsyncSession, user: User) -> Conversation:
    c = (await session.execute(select(Conversation).where(Conversation.user_id == user.id).order_by(Conversation.updated_at.desc()).limit(1))).scalars().first()
    if not c:
        c = Conversation(user_id=user.id, title="محادثة تيليجرام")
        session.add(c)
        await session.flush()
    return c

async def is_banned(session: AsyncSession, tg_id: int) -> bool:
    return (await session.execute(select(BannedUser).where(BannedUser.tg_id == tg_id))).scalars().first() is not None
