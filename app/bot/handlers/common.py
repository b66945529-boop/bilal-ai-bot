from __future__ import annotations
from aiogram import Router, F
from aiogram.filters import Command, CommandStart, CommandObject
from aiogram.types import Message, CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession
from ..keyboards import (main_menu, main_menu_i18n, inline_website, inline_after_answer,
                         inline_language, inline_categories, inline_services,
                         BTN_NEW_ORDER, BTN_PRICES, BTN_WEBSITE, BTN_AI, BTN_DESIGN,
                         BTN_SUPPORT, BTN_ABOUT, BTN_VISIT, BTN_CONTACT, SITE_URL, CONTACT_URL)
from ..texts import t
from ...services.catalog import catalog, prices_text, get_setting, DEFAULT_WELCOME, DEFAULT_ABOUT
from ...services.users import ensure_conversation

router = Router(name="common")

def lang_of(user) -> str:
    return (user.language or "ar") if user else "ar"

async def send_welcome(message: Message, session: AsyncSession, user, edit: bool = False):
    lang = lang_of(user)
    welcome = await get_setting(session, f"welcome_{lang}", "") or await get_setting(session, "welcome", "") or t(lang, "welcome")
    await message.answer(welcome, reply_markup=main_menu_i18n(lang))

@router.message(CommandStart())
async def cmd_start(message: Message, session: AsyncSession, user, command: CommandObject | None = None, **kwargs):
    await ensure_conversation(session, user)
    await send_welcome(message, session, user)

@router.message(Command("help"))
async def cmd_help(message: Message, session: AsyncSession, user):
    lang = lang_of(user)
    await message.answer(t(lang, "help"), reply_markup=main_menu_i18n(lang))

@router.message(Command("about"))
async def cmd_about(message: Message, session: AsyncSession, user):
    lang = lang_of(user)
    about = await get_setting(session, f"about_{lang}", "") or await get_setting(session, "about", "") or t(lang, "about")
    await message.answer(about, reply_markup=inline_website())

@router.message(Command("contact"))
async def cmd_contact(message: Message, session: AsyncSession, user):
    lang = lang_of(user)
    await message.answer(t(lang, "contact"), reply_markup=inline_website())

@router.message(Command("language"))
async def cmd_language(message: Message, session: AsyncSession, user):
    await message.answer("اختر اللغة / Choose your language:", reply_markup=inline_language())

@router.callback_query(F.data.startswith("lang:"))
async def cb_language(cb: CallbackQuery, session: AsyncSession, user, **kwargs):
    lang = cb.data.split(":")[1]
    user.language = lang
    await cb.message.edit_reply_markup(reply_markup=None)
    await cb.answer(t(lang, "lang_changed"))
    await cb.message.answer(t(lang, "lang_changed"), reply_markup=main_menu_i18n(lang))

@router.message(Command("cancel"))
async def cmd_cancel(message: Message, session: AsyncSession, user, state=None, **kwargs):
    from aiogram.fsm.context import FSMContext
    lang = lang_of(user)
    ctx: FSMContext = kwargs.get("state")
    if ctx:
        await ctx.clear()
    await message.answer(t(lang, "cancelled"), reply_markup=main_menu_i18n(lang))

@router.message(F.text == BTN_VISIT)
async def btn_visit(message: Message, session: AsyncSession, user):
    lang = lang_of(user)
    await message.answer("🌐 الموقع الرسمي لبلال علي الكاتب:\n" + SITE_URL, reply_markup=inline_website())

@router.message(F.text == BTN_ABOUT)
async def btn_about(message: Message, session: AsyncSession, user):
    await cmd_about(message, session, user)

@router.message(F.text == BTN_CONTACT)
async def btn_contact(message: Message, session: AsyncSession, user):
    await cmd_contact(message, session, user)

@router.message(Command("services"))
@router.message(F.text == BTN_WEBSITE)
@router.message(F.text == BTN_AI)
@router.message(F.text == BTN_DESIGN)
@router.message(F.text == BTN_SUPPORT)
async def cmd_services(message: Message, session: AsyncSession, user):
    lang = lang_of(user)
    cat = await catalog(session)
    if message.text == BTN_WEBSITE:
        focus = "prog"
    elif message.text == BTN_AI:
        focus = "ai"
    elif message.text == BTN_DESIGN:
        focus = "design"
    elif message.text == BTN_SUPPORT:
        focus = "tech"
    else:
        focus = None
    if focus:
        svcs = [s for s in cat["services"] if s["category"] == focus]
        cat_name = next((c["name_ar"] for c in cat["categories"] if c["key"] == focus), "")
        if svcs:
            lines = [f"🛠️ {cat_name}:\n"]
            for s in svcs[:15]:
                lines.append(f"• {s['name_ar']} — {s['desc_ar'] or ''}")
            lines.append("\nللطلب اضغط «💬 طلب خدمة جديدة» أو أرسل /order")
            await message.answer("\n".join(lines), reply_markup=inline_services(svcs[:15]))
            return
    lines = ["🛠️ خدمات بلال علي الكاتب — اختر القسم:"]
    for c in cat["categories"]:
        lines.append(f"• {c['name_ar']} ({c['name_en']}) — {c['about_ar'] or ''}")
    await message.answer("\n".join(lines), reply_markup=inline_categories(cat["categories"]))

@router.callback_query(F.data.startswith("cat:"))
async def cb_category(cb: CallbackQuery, session: AsyncSession, user, **kwargs):
    key = cb.data.split(":", 1)[1]
    cat = await catalog(session)
    c = next((x for x in cat["categories"] if x["key"] == key), None)
    svcs = [s for s in cat["services"] if s["category"] == key]
    if not c or not svcs:
        await cb.answer("لا توجد خدمات في هذا القسم حالياً", show_alert=True)
        return
    lines = [f"🛠️ {c['name_ar']}\n{c['about_ar'] or ''}\n"]
    for s in svcs:
        lines.append(f"• {s['name_ar']} — {s['desc_ar'] or ''}")
    await cb.message.edit_text("\n".join(lines)[:4000], reply_markup=inline_services(svcs))
    await cb.answer()

@router.message(Command("prices"))
@router.message(F.text == BTN_PRICES)
async def cmd_prices(message: Message, session: AsyncSession, user):
    lang = lang_of(user)
    cat = await catalog(session)
    await message.answer(prices_text(cat, lang), reply_markup=inline_after_answer())

@router.callback_query(F.data == "menu:prices")
async def cb_prices(cb: CallbackQuery, session: AsyncSession, user, **kwargs):
    lang = lang_of(user)
    cat = await catalog(session)
    await cb.message.answer(prices_text(cat, lang), reply_markup=inline_after_answer())
    await cb.answer()
