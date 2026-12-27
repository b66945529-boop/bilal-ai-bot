from __future__ import annotations
import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from ..config import settings
from ..db.models import Order, User
from .orders import order_card
from ..bot.keyboards import inline_admin_order

log = logging.getLogger("notify")

async def admin_ids(session: AsyncSession) -> list[int]:
    ids = list(settings.admin_id_list)
    rows = (await session.execute(select(User).where(User.is_admin == True))).scalars().all()
    for r in rows:
        if r.tg_id not in ids:
            ids.append(r.tg_id)
    return ids

async def notify_admins_new_order(session: AsyncSession, order: Order, bot) -> int:
    if bot is None:
        return 0
    ids = await admin_ids(session)
    sent = 0
    for aid in ids:
        try:
            await bot.send_message(aid, order_card(order), reply_markup=inline_admin_order(order.id, order.status))
            sent += 1
        except Exception as e:
            log.warning("admin notify failed %s: %s", aid, e)
    return sent

async def notify_customer_status(session: AsyncSession, order: Order, bot) -> None:
    if bot is None:
        return
    from .orders import STATUS_LABELS
    label = STATUS_LABELS.get(order.status, order.status)
    try:
        await bot.send_message(order.tg_id, f"📬 تحديث على طلبك #{order.id}\n\nالحالة الحالية: {label}")
    except Exception as e:
        log.warning("customer notify failed %s: %s", order.tg_id, e)
