import os, pytest
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./data/test_bot.db"
os.environ["BOT_TOKEN"] = "123456:TESTTOKEN"
os.environ["ADMIN_IDS"] = "777"
os.environ["ADMIN_IDS"] = "777"
from sqlalchemy import select
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties

from app.bot.main import build_dispatcher
from app.db.session import engine, SessionLocal
from app.db.models import Base, User, Order
from app.services.site_sync import load_snapshot
from tests.bot_harness import FakeSession, make_update

@pytest.fixture
async def fresh_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with SessionLocal() as s:
        await load_snapshot(s); await s.commit()

@pytest.mark.asyncio
async def test_start_and_prices(fresh_db):
    session = FakeSession()
    bot = Bot(token="123456:TESTTOKEN", session=session, default=DefaultBotProperties())
    dp = build_dispatcher(reload=True)
    await dp.feed_update(bot, make_update(1, 1001, "/start"))
    assert any("مرحباً بك في BILAL AI" in (getattr(r, "text", "") or "") for r in session.requests)
    session.requests.clear()
    await dp.feed_update(bot, make_update(2, 1001, "كم سعر موقع شخصي؟"))
    texts = [getattr(r, "text", "") or "" for r in session.requests]
    assert any("100,000" in t or "200,000" in t for t in texts), texts
    async with SessionLocal() as s:
        u = (await s.execute(select(User).where(User.tg_id == 1001))).scalars().first()
        assert u and u.msg_count >= 1

@pytest.mark.asyncio
async def test_full_order_flow_notifies_admin(fresh_db):
    session = FakeSession()
    bot = Bot(token="123456:TESTTOKEN", session=session, default=DefaultBotProperties())
    dp = build_dispatcher(reload=True)
    uid = 2002
    await dp.feed_update(bot, make_update(10, uid, "/order"))
    await dp.feed_update(bot, make_update(11, uid, "أحمد محمد"))
    # pick first service button
    from app.db.models import Service
    async with SessionLocal() as s:
        svc = (await s.execute(select(Service).order_by(Service.sort))).scalars().first()
    await dp.feed_update(bot, make_update(12, uid, callback=f"svc:{svc.id}"))
    for i, txt in enumerate(["أريد موقع تعريفي لشركتي", "200000", "تصميم عصري متجاوب", "بعد شهر", "تخطي"], start=20):
        await dp.feed_update(bot, make_update(i, uid, txt))
    session.requests.clear()
    await dp.feed_update(bot, make_update(30, uid, callback="order:confirm"))
    async with SessionLocal() as s:
        o = (await s.execute(select(Order).where(Order.tg_id == uid))).scalars().first()
        assert o and o.status == "new" and o.customer_name == "أحمد محمد" and o.service_name == svc.name_ar
    # admin notification to ADMIN_IDS=777
    adm = [r for r in session.requests if r.__class__.__name__ == "SendMessage" and str(r.chat_id) == "777"]
    assert adm and "طلب خدمة جديد" in adm[0].text and "أحمد محمد" in adm[0].text
    assert adm[0].reply_markup is not None

@pytest.mark.asyncio
async def test_admin_guard_and_status_update(fresh_db):
    session = FakeSession()
    bot = Bot(token="123456:TESTTOKEN", session=session, default=DefaultBotProperties())
    dp = build_dispatcher(reload=True)
    await dp.feed_update(bot, make_update(40, 3003, "/admin"))
    assert any("مخصص للمشرف" in (getattr(r, "text", "") or "") for r in session.requests)
    session.requests.clear()
    await dp.feed_update(bot, make_update(41, 777, "/admin"))
    assert any("لوحة المشرف" in (getattr(r, "text", "") or "") for r in session.requests)
    # create order then admin accepts via callback
    from app.services.users import get_or_create_user
    from app.services.orders import create_order
    async with SessionLocal() as s:
        u = await get_or_create_user(s, 4004, "c4", "C4")
        o = await create_order(s, u, {"customer_name":"س","service_name":"x","description":"d","budget":"1"})
        await s.commit(); oid = o.id
    session.requests.clear()
    await dp.feed_update(bot, make_update(50, 777, callback=f"adm:accept:{oid}"))
    async with SessionLocal() as s:
        o2 = await s.get(Order, oid); assert o2.status == "accepted"

@pytest.mark.asyncio
async def test_language_and_ai_fallback(fresh_db):
    session = FakeSession()
    bot = Bot(token="123456:TESTTOKEN", session=session, default=DefaultBotProperties())
    dp = build_dispatcher(reload=True)
    await dp.feed_update(bot, make_update(60, 5005, "/language"))
    await dp.feed_update(bot, make_update(61, 5005, callback="lang:en"))
    session.requests.clear()
    await dp.feed_update(bot, make_update(62, 5005, "hello"))
    assert any(getattr(r, "text", "") for r in session.requests)
