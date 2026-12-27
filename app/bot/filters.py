from __future__ import annotations
from aiogram.filters import BaseFilter
from aiogram.types import TelegramObject
from sqlalchemy.ext.asyncio import AsyncSession
from ..config import settings

class IsAdmin(BaseFilter):
    async def __call__(self, event: TelegramObject, session: AsyncSession | None = None, user=None, **kwargs) -> bool:
        tg = None
        if hasattr(event, "from_user") and event.from_user:
            tg = event.from_user.id
        if tg is None:
            return False
        return tg in settings.admin_id_list or bool(user and getattr(user, "is_admin", False))
