from __future__ import annotations
from datetime import timezone
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from ..db.models import Order, User

STATUS_LABELS = {
    "new": "طلب جديد",
    "reviewing": "قيد المراجعة",
    "accepted": "تم القبول",
    "rejected": "مرفوض",
}
STATUS_EMOJI = {"new": "🆕", "reviewing": "🔎", "accepted": "✅", "rejected": "❌"}

async def create_order(session: AsyncSession, user: User, data: dict) -> Order:
    o = Order(
        user_id=user.id, tg_id=user.tg_id, tg_username=user.username,
        customer_name=data["customer_name"], service_id=data.get("service_id"),
        service_name=data.get("service_name"), description=data["description"],
        budget=data.get("budget", ""), specs=data.get("specs", ""),
        deadline=data.get("deadline", ""), contact=data.get("contact", ""),
        status="new",
    )
    session.add(o)
    user.order_count = (user.order_count or 0) + 1
    await session.flush()
    return o

def order_card(o: Order, lang: str = "ar") -> str:
    who = f"@{o.tg_username}" if o.tg_username else "—"
    return (
        "📩 طلب خدمة جديد\n\n"
        f"👤 اسم العميل: {o.customer_name}\n"
        f"🆔 Telegram ID: {o.tg_id}\n"
        f"🛠️ الخدمة: {o.service_name or '—'}\n"
        f"📝 تفاصيل المشروع: {o.description}\n"
        f"💰 الميزانية: {o.budget or '—'}\n"
        f"⚙️ المواصفات: {o.specs or '—'}\n"
        f"📅 موعد التسليم: {o.deadline or '—'}\n"
        f"📞 التواصل: {o.contact or who}\n\n"
        f"الحالة: {STATUS_LABELS.get(o.status,'طلب جديد')}\n"
        f"🔖 رقم الطلب: #{o.id}"
    )

def client_summary(data: dict) -> str:
    return (
        "📋 ملخص طلبك:\n\n"
        f"👤 الاسم: {data.get('customer_name','')}\n"
        f"🛠️ الخدمة: {data.get('service_name','')}\n"
        f"📝 الوصف: {data.get('description','')}\n"
        f"💰 الميزانية: {data.get('budget','')}\n"
        f"⚙️ المواصفات: {data.get('specs','') or '—'}\n"
        f"📅 موعد التسليم: {data.get('deadline','') or '—'}\n"
        f"📞 التواصل: {data.get('contact','') or '—'}"
    )

async def order_stats(session: AsyncSession) -> dict:
    total = (await session.execute(select(func.count(Order.id)))).scalar() or 0
    rows = (await session.execute(select(Order.status, func.count(Order.id)).group_by(Order.status))).all()
    by = {r[0]: r[1] for r in rows}
    top = (await session.execute(
        select(Order.service_name, func.count(Order.id).label("c")).group_by(Order.service_name).order_by(func.count(Order.id).desc()).limit(5)
    )).all()
    return {"total": total, "new": by.get("new", 0), "reviewing": by.get("reviewing", 0),
            "accepted": by.get("accepted", 0), "rejected": by.get("rejected", 0),
            "top_services": [(r[0] or "غير محدد", r[1]) for r in top]}
