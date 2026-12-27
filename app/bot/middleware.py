from __future__ import annotations
from typing import Any, Awaitable, Callable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update, Message, CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession
from ..db.session import SessionLocal
from ..db.models import User
from ..services.users import get_or_create_user, is_banned
from ..config import settings
from ..services.catalog import get_setting

class DbSessionMiddleware(BaseMiddleware):
    async def __call__(self, handler, event: TelegramObject, data: dict[str, Any]):
        async with SessionLocal() as session:
            data["session"] = session
            try:
                result = await handler(event, data)
                await session.commit()
                return result
            except Exception:
                await session.rollback()
                raise

class AccessMiddleware(BaseMiddleware):
    """Registers the user, blocks banned users and respects the global bot_enabled switch."""
    async def __call__(self, handler, event: TelegramObject, data: dict[str, Any]):
        session: AsyncSession = data["session"]
        tg_user = data.get("event_from_user")
        if tg_user is None:
            return await handler(event, data)
        is_admin = tg_user.id in settings.admin_id_list
        if await is_banned(session, tg_user.id) and not is_admin:
            if isinstance(event, Message):
                await event.answer("🚫 تم حظرك من استخدام هذا البوت. للاستفسار: @Dejtalf")
            elif isinstance(event, CallbackQuery):
                await event.answer("🚫 تم حظرك من استخدام هذا البوت.", show_alert=True)
            return None
        enabled = (await get_setting(session, "bot_enabled", "true")).lower() != "false"
        if not enabled and not is_admin and isinstance(event, Message):
            # allow only admins while the bot is disabled
            return await event.answer("⏸️ البوت متوقف مؤقتاً. حاول لاحقاً.")
        user = await get_or_create_user(session, tg_user.id, tg_user.username, tg_user.full_name)
        user.is_admin = is_admin
        data["user"] = user
        data["is_admin"] = is_admin
        return await handler(event, data)
