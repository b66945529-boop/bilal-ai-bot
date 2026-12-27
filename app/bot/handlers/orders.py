from __future__ import annotations
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from ..states import OrderForm
from ..keyboards import inline_services, inline_confirm, main_menu_i18n, BTN_NEW_ORDER, inline_after_answer
from ..texts import t
from ...services.catalog import catalog
from ...services.orders import create_order, client_summary
from ...config import settings

router = Router(name="orders")
DATA_KEY = "order_data"

def lang_of(user) -> str:
    return (user.language or "ar") if user else "ar"

async def _begin(message: Message, session: AsyncSession, user, state: FSMContext):
    lang = lang_of(user)
    await state.set_state(OrderForm.name)
    await state.update_data({DATA_KEY: {}})
    await message.answer(t(lang, "order_start"))

@router.message(Command("order"))
@router.message(F.text == BTN_NEW_ORDER)
async def cmd_order(message: Message, session: AsyncSession, user, state: FSMContext):
    await _begin(message, session, user, state)

@router.callback_query(F.data == "order:start")
async def cb_order_start(cb: CallbackQuery, session: AsyncSession, user, state: FSMContext, **kwargs):
    await _begin(cb.message, session, user, state)
    await cb.answer()

@router.message(OrderForm.name, F.text)
async def step_name(message: Message, session: AsyncSession, user, state: FSMContext):
    lang = lang_of(user)
    name = (message.text or "").strip()[:160]
    if len(name) < 2:
        await message.answer("الاسم قصير جداً — اكتب اسمك الكامل:")
        return
    d = (await state.get_data()).get(DATA_KEY, {})
    d["customer_name"] = name
    await state.update_data({DATA_KEY: d})
    await state.set_state(OrderForm.service)
    cat = await catalog(session)
    await message.answer(t(lang, "ask_service"), reply_markup=inline_services(cat["services"]))

@router.callback_query(OrderForm.service, F.data.startswith("svc:"), **{})
async def cb_service(cb: CallbackQuery, session: AsyncSession, user, state: FSMContext):
    lang = lang_of(user)
    try:
        sid = int(cb.data.split(":")[1])
    except Exception:
        await cb.answer()
        return
    cat = await catalog(session)
    svc = next((s for s in cat["services"] if s["id"] == sid), None)
    if not svc:
        await cb.answer("الخدمة غير متاحة", show_alert=True)
        return
    d = (await state.get_data()).get(DATA_KEY, {})
    d["service_id"] = svc["id"]; d["service_name"] = svc["name_ar"]
    await state.update_data({DATA_KEY: d})
    await state.set_state(OrderForm.description)
    await cb.message.answer(f"✅ اخترت: {svc['name_ar']}\n\n" + t(lang, "ask_desc"))
    await cb.answer()

@router.callback_query(OrderForm.service, F.data == "order:custom_service")
async def cb_custom_service(cb: CallbackQuery, state: FSMContext, **kwargs):
    await cb.message.answer("🛠️ اكتب اسم الخدمة التي تريدها:")
    await cb.answer()

@router.message(OrderForm.service, F.text)
async def step_service(message: Message, session: AsyncSession, user, state: FSMContext):
    lang = lang_of(user)
    cat = await catalog(session)
    q = (message.text or "").strip()
    match = next((s for s in cat["services"] if q in s["name_ar"] or q.lower() in (s["name_en"] or "").lower()), None)
    d = (await state.get_data()).get(DATA_KEY, {})
    if match:
        d["service_id"] = match["id"]; d["service_name"] = match["name_ar"]
        await state.update_data({DATA_KEY: d})
        await state.set_state(OrderForm.description)
        await message.answer(f"✅ {match['name_ar']}\n\n" + t(lang, "ask_desc"))
        return
    d["service_id"] = None; d["service_name"] = q[:200]
    await state.update_data({DATA_KEY: d})
    await state.set_state(OrderForm.description)
    await message.answer(t(lang, "ask_desc"))

@router.callback_query(F.data == "order:cancel")
async def cb_cancel(cb: CallbackQuery, session: AsyncSession, user, state: FSMContext, **kwargs):
    lang = lang_of(user)
    await state.clear()
    await cb.message.answer(t(lang, "cancelled"), reply_markup=main_menu_i18n(lang))
    await cb.answer()

@router.message(OrderForm.description, F.text)
async def step_desc(message: Message, state: FSMContext, user):
    lang = lang_of(user)
    d = (await state.get_data()).get(DATA_KEY, {})
    d["description"] = (message.text or "").strip()[:4000]
    await state.update_data({DATA_KEY: d})
    await state.set_state(OrderForm.budget)
    await message.answer(t(lang, "ask_budget"))

@router.message(OrderForm.budget, F.text)
async def step_budget(message: Message, state: FSMContext, user):
    lang = lang_of(user)
    d = (await state.get_data()).get(DATA_KEY, {})
    d["budget"] = (message.text or "").strip()[:120]
    await state.update_data({DATA_KEY: d})
    await state.set_state(OrderForm.specs)
    await message.answer(t(lang, "ask_specs"))

@router.message(OrderForm.specs, F.text)
async def step_specs(message: Message, state: FSMContext, user):
    lang = lang_of(user)
    d = (await state.get_data()).get(DATA_KEY, {})
    d["specs"] = (message.text or "").strip()[:4000]
    await state.update_data({DATA_KEY: d})
    await state.set_state(OrderForm.deadline)
    await message.answer(t(lang, "ask_deadline"))

@router.message(OrderForm.deadline, F.text)
async def step_deadline(message: Message, state: FSMContext, user):
    lang = lang_of(user)
    d = (await state.get_data()).get(DATA_KEY, {})
    d["deadline"] = (message.text or "").strip()[:120]
    await state.update_data({DATA_KEY: d})
    await state.set_state(OrderForm.contact)
    await message.answer(t(lang, "ask_contact"))

@router.message(OrderForm.contact, F.text)
async def step_contact(message: Message, session: AsyncSession, state: FSMContext, user):
    lang = lang_of(user)
    d = (await state.get_data()).get(DATA_KEY, {})
    contact = (message.text or "").strip()[:200]
    if contact.lower() in ("تخطي", "skip", "-", "لا يوجد", "none"):
        contact = ""
    d["contact"] = contact
    if not contact and user.username:
        d["contact"] = f"@{user.username}"
    await state.update_data({DATA_KEY: d})
    await state.set_state(OrderForm.confirm)
    await message.answer(t(lang, "confirm") + "\n\n" + client_summary(d), reply_markup=inline_confirm())

@router.callback_query(OrderForm.confirm, F.data == "order:restart")
async def cb_restart(cb: CallbackQuery, session: AsyncSession, user, state: FSMContext, **kwargs):
    await cb.answer()
    await _begin(cb.message, session, user, state)

@router.callback_query(OrderForm.confirm, F.data == "order:confirm")
async def cb_confirm(cb: CallbackQuery, session: AsyncSession, user, state: FSMContext, bot=None, **kwargs):
    lang = lang_of(user)
    d = (await state.get_data()).get(DATA_KEY, {})
    if not d.get("customer_name") or not d.get("description"):
        await cb.answer("الطلب غير مكتمل", show_alert=True)
        return
    order = await create_order(session, user, d)
    await state.clear()
    await cb.message.edit_reply_markup(reply_markup=None)
    await cb.message.answer(t(lang, "saved").format(oid=order.id), reply_markup=inline_after_answer())
    await cb.answer("✅ تم حفظ الطلب")
    # notify admins
    from ...services.notifications import notify_admins_new_order
    await notify_admins_new_order(session, order, bot or cb.bot)
