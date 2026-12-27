import os, pytest
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./data/test_bot.db"
os.environ["BOT_TOKEN"] = "123456:TESTTOKEN"
os.environ["ADMIN_IDS"] = "777"
from sqlalchemy import select
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from app.bot.main import build_dispatcher
from app import config
from app.db.session import engine, SessionLocal
from app.db.models import Base, Message as Msg, Conversation, User
from app.services.site_sync import load_snapshot
from app.services import ai as ai_mod
from tests.bot_harness import FakeSession, make_update

@pytest.fixture
async def fresh_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with SessionLocal() as s:
        await load_snapshot(s); await s.commit()

@pytest.mark.asyncio
async def test_ai_is_used_when_configured(fresh_db, monkeypatch):
    async def fake_chat(messages, cat):
        assert len(cat["services"]) == 44
        assert messages[-1]["content"] == "شنو تسوون؟"
        return "نحن نبني المواقع والأنظمة ✨"
    session = FakeSession()
    bot = Bot(token="123456:TESTTOKEN", session=session, default=DefaultBotProperties())
    dp = build_dispatcher(reload=True)
    import app.bot.handlers.chat as chat_mod
    monkeypatch.setattr(chat_mod, "chat_completion", fake_chat)
    await dp.feed_update(bot, make_update(1, 9001, "شنو تسوون؟"))
    assert any("نحن نبني المواقع" in (getattr(r,"text","") or "") for r in session.requests)
    async with SessionLocal() as s:
        conv = (await s.execute(select(Conversation))).scalars().first()
        msgs = (await s.execute(select(Msg).where(Msg.conversation_id == conv.id).order_by(Msg.id))).scalars().all()
        assert [m.role for m in msgs] == ["user", "assistant"]

@pytest.mark.asyncio
async def test_ai_failure_falls_back(fresh_db, monkeypatch):
    async def failing(messages, cat): return ""
    session = FakeSession()
    bot = Bot(token="123456:TESTTOKEN", session=session, default=DefaultBotProperties())
    dp = build_dispatcher(reload=True)
    import app.bot.handlers.chat as chat_mod
    monkeypatch.setattr(chat_mod, "chat_completion", failing)
    await dp.feed_update(bot, make_update(2, 9002, "كم سعر متجر إلكتروني؟"))
    assert any("250,000" in (getattr(r,"text","") or "") for r in session.requests)

@pytest.mark.asyncio
async def test_rate_limit_blocks_spam(fresh_db, monkeypatch):
    async def fake_chat(messages, cat): return "ok"
    session = FakeSession()
    bot = Bot(token="123456:TESTTOKEN", session=session, default=DefaultBotProperties())
    dp = build_dispatcher(reload=True)
    import app.bot.handlers.chat as chat_handler
    monkeypatch.setattr(chat_handler, "chat_completion", fake_chat)
    chat_handler._buckets.clear()
    monkeypatch.setattr(chat_handler.settings, "rate_limit_messages", 3, raising=False)
    for i in range(5):
        await dp.feed_update(bot, make_update(100+i, 9003, f"سؤال {i}"))
    assert any("⏳" in (getattr(r,"text","") or "") for r in session.requests)

@pytest.mark.asyncio
async def test_ai_prompt_contains_catalog():
    cat = {"categories":[{"key":"prog","name_ar":"البرمجة","name_en":"Dev"}],
           "services":[{"id":1,"slug":"s1","category":"prog","name_ar":"موقع","name_en":"Site","desc_ar":"وصف","desc_en":"","keywords":""}],
           "packages":[{"key":"p","name_ar":"باقة","name_en":"Pack","min":1000,"max":2000}],
           "faqs":[{"q_ar":"س","a_ar":"ج","q_en":"","a_en":""}],"projects":[]}
    p = ai_mod.build_system_prompt(cat)
    assert "موقع" in p and "1,000" in p and "@Dejtalf" in p
