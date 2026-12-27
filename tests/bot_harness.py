from __future__ import annotations
import itertools, json
from typing import Any, AsyncGenerator
from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.methods import TelegramMethod
from aiogram.methods.base import TelegramType
from aiogram.types import Update, Message, User as TgUser, Chat
import datetime as dt

class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.requests: list[TelegramMethod] = []
        self._mid = itertools.count(1000)

    async def make_request(self, bot: Bot, method: TelegramMethod[TelegramType], timeout: int | None = None) -> Any:
        self.requests.append(method)
        name = method.__class__.__name__
        if name == "SendMessage":
            return Message(message_id=next(self._mid), date=dt.datetime.now(dt.timezone.utc),
                           chat=Chat(id=method.chat_id, type="private"), text=method.text or "")
        if name in ("EditMessageReplyMarkup", "EditMessageText", "AnswerCallbackQuery", "SetMyCommands", "SetWebhook"):
            return True
        if name == "GetMe":
            return TgUser(id=999, is_bot=True, first_name="BILAL AI", username="bilal_ai_bot")
        return True

    async def stream_content(self, *a, **kw) -> AsyncGenerator[bytes, None]:
        yield b""

    async def close(self):
        pass

def make_update(update_id: int, user_id: int, text: str | None = None, callback: str | None = None, username: str = "customer", first_name: str = "عميل") -> Update:
    u = TgUser(id=user_id, is_bot=False, first_name=first_name, username=username)
    chat = Chat(id=user_id, type="private")
    if text is not None:
        return Update(update_id=update_id, message=Message(message_id=update_id, date=dt.datetime.now(dt.timezone.utc), chat=chat, from_user=u, text=text))
    return Update(update_id=update_id, callback_query={
        "id": str(update_id), "chat_instance": "ci", "from": u.model_dump(), "data": callback,
        "message": {"message_id": 1, "date": int(dt.datetime.now(dt.timezone.utc).timestamp()), "chat": {"id": user_id, "type": "private"}, "text": "x"},
    })
