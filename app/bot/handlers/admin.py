from __future__ import annotations
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from ..keyboards import inline_admin_order, inline_admin_broadcast_confirm, CONTACT_URL
from ...db.models import Order, User, Broadcast, BannedUser
from ...services.orders import STATUS_LABELS, order_stats
from ...config import settings
from ..states import AdminStates

router = Router(name="admin")

async def _is_admin_cb(cb, session: AsyncSession) -> bool:
    if cb.from_user.id in settings.admin_id_list:
        return True
    row = (await session.execute(select(User).where(User.tg_id == cb.from_user.id, User.is_admin == True))).scalars().first()
    return row is not None

def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_id_list

async def _guard(message: Message, session: AsyncSession) -> bool:
    rows = (await session.execute(select(User).where(User.tg_id == message.from_user.id, User.is_admin == True))).scalars().first()
    if message.from_user.id in settings.admin_id_list or rows:
        return True
    await message.answer("⛔ هذا الأمر مخصص للمشرف فقط.")
    return False

@router.message(Command("admin"))
async def cmd_admin(message: Message, session: AsyncSession):
    if not await _guard(message, session):
        return
    await message.answer(
        "🛡️ لوحة المشرف — الأوامر:\n\n"
        "/stats — إحصائيات\n"
        "/orders — الطلبات\n"
        "/broadcast — إرسال جماعي\n"
        "/ban <id> — حظر مستخدم\n"
        "/unban <id> — إلغاء الحظر\n"
        "/togglebot — تفعيل/تعطيل البوت\n"
        "/setwelcome <نص> — تعديل رسالة الترحيب\n"
        "أو افتح لوحة الإدارة الكاملة من الموقع: /panel"
    )

@router.message(Command("stats"))
async def cmd_stats(message: Message, session: AsyncSession):
    if not await _guard(message, session):
        return
    st = await order_stats(session)
    users = (await session.execute(select(func.count(User.id)))).scalar() or 0
    convs = (await session.execute(select(func.count(User.id)).where(User.msg_count > 0))).scalar() or 0
    top = "\n".join(f"• {n}: {c}" for n, c in st["top_services"]) or "—"
    await message.answer(
        f"📊 إحصائيات البوت:\n\n"
        f"👥 المستخدمون: {users}\n"
        f"💬 المحادثات النشطة: {convs}\n"
        f"📩 الطلبات: {st['total']}\n"
        f"🆕 جديدة: {st['new']}\n"
        f"🔎 قيد المراجعة: {st['reviewing']}\n"
        f"✅ مقبولة: {st['accepted']}\n"
        f"❌ مرفوضة: {st['rejected']}\n\n"
        f"🔝 أكثر الخدمات طلباً:\n{top}"
    )

@router.message(Command("orders"))
async def cmd_orders(message: Message, session: AsyncSession):
    if not await _guard(message, session):
        return
    rows = (await session.execute(select(Order).order_by(Order.id.desc()).limit(10))).scalars().all()
    if not rows:
        await message.answer("لا توجد طلبات بعد.")
        return
    for o in rows:
        await message.answer(
            f"📩 طلب #{o.id} — {STATUS_LABELS.get(o.status, o.status)}\n"
            f"👤 {o.customer_name}\n🛠️ {o.service_name or '—'}\n"
            f"💰 {o.budget or '—'} | 📅 {o.deadline or '—'}",
            reply_markup=inline_admin_order(o.id, o.status),
        )

@router.callback_query(F.data.startswith("adm:"))
async def cb_admin_order(cb: CallbackQuery, session: AsyncSession, bot=None, **kwargs):
    if not await _is_admin_cb(cb, session):
        await cb.answer("⛔ غير مصرّح", show_alert=True)
        return
    parts = cb.data.split(":")
    action = parts[1]
    if action == "broadcast":
        return await _cb_broadcast(cb, session, kwargs.get("state"))
    try:
        oid = int(parts[2])
    except Exception:
        await cb.answer()
        return
    order = (await session.execute(select(Order).where(Order.id == oid))).scalars().first()
    if not order:
        await cb.answer("الطلب غير موجود", show_alert=True)
        return
    if action == "contact":
        await cb.answer()
        info = f"📞 تواصل مع العميل {order.customer_name}:\n"
        info += f"Telegram: {'@' + order.tg_username if order.tg_username else ''}\nID: {order.tg_id}\n"
        if order.contact: info += f"بيانات التواصل: {order.contact}\n"
        info += f"https://t.me/{order.tg_username}" if order.tg_username else ""
        await cb.message.answer(info, reply_markup=inline_admin_order(order.id, order.status))
        return
    mapping = {"accept": "accepted", "reject": "rejected", "review": "reviewing"}
    new_status = mapping.get(action)
    if not new_status:
        await cb.answer()
        return
    order.status = new_status
    await cb.message.edit_reply_markup(reply_markup=inline_admin_order(order.id, order.status))
    await cb.message.answer(f"✅ تم تحديث الطلب #{order.id} → {STATUS_LABELS[new_status]}")
    await cb.answer("تم التحديث")
    from ...services.notifications import notify_customer_status
    await notify_customer_status(session, order, bot or cb.bot)

@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, session: AsyncSession, state: FSMContext):
    if not await _guard(message, session):
        return
    await state.set_state(AdminStates.broadcast_text)
    await message.answer("📢 اكتب نص الرسالة التي تريد إرسالها لجميع المستخدمين:")

@router.message(AdminStates.broadcast_text, F.text)
async def step_broadcast_text(message: Message, session: AsyncSession, state: FSMContext):
    if not await _guard(message, session):
        return
    await state.update_data({"broadcast_text": message.text})
    await state.set_state(AdminStates.broadcast_confirm)
    await message.answer("📢 معاينة الرسالة:\n\n" + message.text + "\n\nهل تريد الإرسال للجميع؟", reply_markup=inline_admin_broadcast_confirm())

@router.callback_query(F.data == "adm:broadcast:confirm")
async def confirm_broadcast(cb: CallbackQuery, session: AsyncSession, state: FSMContext, bot=None, **kwargs):
    if not await _is_admin_cb(cb, session):
        await cb.answer("⛔ غير مصرّح", show_alert=True)
        return
    data = await state.get_data()
    text = data.get("broadcast_text")
    if not text:
        await cb.answer("لا يوجد نص", show_alert=True)
        return
    await state.clear()
    users = (await session.execute(select(User).where(User.is_banned == False))).scalars().all()
    sent = failed = 0
    b = Broadcast(text=text, status="queued", created_by=cb.from_user.id)
    session.add(b); await session.flush()
    for u in users:
        try:
            await (bot or cb.bot).send_message(u.tg_id, text)
            sent += 1
        except Exception:
            failed += 1
    b.status = "sent"; b.sent_count = sent; b.failed_count = failed
    await cb.message.edit_reply_markup(reply_markup=None)
    await cb.message.answer(f"✅ تم الإرسال: {sent} نجح، {failed} فشل")
    await cb.answer()

@router.callback_query(F.data == "adm:broadcast:cancel")
async def cancel_broadcast(cb: CallbackQuery, state: FSMContext, **kwargs):
    await state.clear()
    await cb.message.edit_reply_markup(reply_markup=None)
    await cb.message.answer("❌ تم إلغاء الإرسال الجماعي")
    await cb.answer()

@router.message(Command("ban"))
async def cmd_ban(message: Message, session: AsyncSession):
    if not await _guard(message, session): return
    parts = (message.text or "").split()
    if len(parts) < 2 or not parts[1].lstrip("-").isdigit():
        await message.answer("الاستخدام: /ban <telegram_id> [سبب]")
        return
    tg_id = int(parts[1]); reason = " ".join(parts[2:])[:300]
    u = (await session.execute(select(User).where(User.tg_id == tg_id))).scalars().first()
    if u: u.is_banned = True
    if not (await session.execute(select(BannedUser).where(BannedUser.tg_id == tg_id))).scalars().first():
        session.add(BannedUser(tg_id=tg_id, reason=reason))
    await message.answer(f"🚫 تم حظر {tg_id}")

@router.message(Command("unban"))
async def cmd_unban(message: Message, session: AsyncSession):
    if not await _guard(message, session): return
    parts = (message.text or "").split()
    if len(parts) < 2 or not parts[1].isdigit():
        await message.answer("الاستخدام: /unban <telegram_id>")
        return
    tg_id = int(parts[1])
    row = (await session.execute(select(BannedUser).where(BannedUser.tg_id == tg_id))).scalars().first()
    if row: await session.delete(row)
    u = (await session.execute(select(User).where(User.tg_id == tg_id))).scalars().first()
    if u: u.is_banned = False
    await message.answer(f"✅ تم إلغاء الحظر عن {tg_id}")

@router.message(Command("togglebot"))
async def cmd_toggle(message: Message, session: AsyncSession):
    if not await _guard(message, session): return
    from ...services.catalog import get_setting, set_setting
    cur = (await get_setting(session, "bot_enabled", "true")).lower() != "false"
    await set_setting(session, "bot_enabled", "false" if cur else "true")
    await message.answer("⏸️ البوت معطّل الآن." if cur else "▶️ البوت مفعّل الآن.")

@router.message(Command("setwelcome"))
async def cmd_setwelcome(message: Message, session: AsyncSession):
    if not await _guard(message, session): return
    text = (message.text or "").partition(" ")[2].strip()
    if not text:
        await message.answer("الاستخدام: /setwelcome <النص الجديد>")
        return
    from ...services.catalog import set_setting
    await set_setting(session, "welcome", text)
    await message.answer("✅ تم تحديث رسالة الترحيب.")

@router.message(Command("panel"))
async def cmd_panel(message: Message):
    url = settings.webhook_base_url.rstrip("/") + "/admin" if settings.webhook_base_url else "http://localhost:8000/admin"
    await message.answer(f"🖥️ لوحة الإدارة: {url}")
