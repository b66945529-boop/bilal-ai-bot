import pytest
from sqlalchemy import select
from app.services.catalog import catalog, prices_text, get_setting, set_setting
from app.services.orders import create_order, order_stats, order_card
from app.services.users import get_or_create_user
from app.db.models import User, Order

@pytest.mark.asyncio
async def test_snapshot_seeded(db):
    cat = await catalog(db)
    assert len(cat["categories"]) == 6
    assert len(cat["services"]) == 44
    assert len(cat["packages"]) == 12
    assert len(cat["faqs"]) == 8
    assert len(cat["projects"]) == 3
    txt = prices_text(cat, "ar")
    assert "75,000" in txt and "500,000" in txt

@pytest.mark.asyncio
async def test_order_flow_and_stats(db):
    u = await get_or_create_user(db, 555001, "testuser", "Test User")
    o = await create_order(db, u, {"customer_name": "علي", "service_name": "موقع شخصي", "description": "موقع تعريفي", "budget": "150000"})
    await db.commit()
    assert o.id and o.status == "new"
    card = order_card(o)
    assert "طلب خدمة جديد" in card and "علي" in card and str(o.tg_id) in card
    st = await order_stats(db)
    assert st["new"] == 1 and st["total"] == 1
    o.status = "accepted"; await db.commit()
    st2 = await order_stats(db)
    assert st2["accepted"] == 1 and st2["new"] == 0

@pytest.mark.asyncio
async def test_settings_roundtrip(db):
    assert await get_setting(db, "bot_enabled", "true") == "true"
    await set_setting(db, "bot_enabled", "false"); await db.commit()
    assert await get_setting(db, "bot_enabled", "true") == "false"
