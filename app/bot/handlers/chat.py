from __future__ import annotations
import time
from collections import defaultdict, deque
from aiogram import Router, F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from ...db.models import Message as Msg, User, Conversation
from ...services.catalog import catalog, get_setting
from ...services.ai import chat_completion, offline_reply
from ...services.users import ensure_conversation
from ...config import settings
from ..keyboards import inline_after_answer
from ..texts import t

router = Router(name="chat")
_buckets: dict[int, deque] = defaultdict(deque)

def allow(tg_id: int) -> bool:
    now = time.time()
    q = _buckets[tg_id]
    while q and now - q[0] > settings.rate_limit_window_seconds:
        q.popleft()
    if len(q) >= settings.rate_limit_messages:
        return False
    q.append(now)
    return True

@router.message(F.text & ~F.text.startswith("/"))
async def on_text(message: Message, session: AsyncSession, user, state: FSMContext):
    cur_state = await state.get_state()
    if cur_state:  # handled by FSM routers
        return
    lang = user.language or "ar"
    if not allow(user.id):
        await message.answer(t(lang, "rate_limited"))
        return
    if message.text in ("/cancel",):
        return
    text = (message.text or "").strip()
    if not text:
        return

    conv = await ensure_conversation(session, user)
    user.msg_count = (user.msg_count or 0) + 1

    history_rows = (await session.execute(
        select(Msg).where(Msg.conversation_id == conv.id).order_by(Msg.id.desc()).limit(settings.ai_context_messages)
    )).scalars().all()
    history = [{"role": r.role, "content": r.content} for r in reversed(history_rows)]

    session.add(Msg(conversation_id=conv.id, role="user", content=text, tg_message_id=message.message_id))
    await session.flush()

    cat = await catalog(session)
    save_history = (await get_setting(session, "save_history", "true")).lower() != "false"
    msgs = history + [{"role": "user", "content": text}]
    reply = await chat_completion(msgs, cat)
    if not reply:
        reply = offline_reply(text, cat, lang)
    if save_history:
        session.add(Msg(conversation_id=conv.id, role="assistant", content=reply))
    await message.answer(reply, reply_markup=inline_after_answer())
