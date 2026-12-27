from __future__ import annotations
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton, WebAppInfo

SITE_URL = "https://bilal-al-harbawi-sj.app.pally.site"
CONTACT_URL = "https://t.me/Dejtalf"
CONTACT_USER = "@Dejtalf"

BTN_NEW_ORDER = "💬 طلب خدمة جديدة"
BTN_PRICES = "💰 قائمة الأسعار"
BTN_WEBSITE = "🌐 إنشاء موقع إلكتروني"
BTN_AI = "🤖 خدمات الذكاء الاصطناعي"
BTN_DESIGN = "🎨 التصميم والواجهات"
BTN_SUPPORT = "🛠️ الدعم التقني"
BTN_ABOUT = "👨‍💻 معلومات عن بلال"
BTN_VISIT = "🌐 زيارة الموقع الرسمي"
BTN_CONTACT = "📞 التواصل مع بلال"

MAIN_BUTTONS = [
    [BTN_NEW_ORDER], [BTN_PRICES], [BTN_WEBSITE], [BTN_AI], [BTN_DESIGN],
    [BTN_SUPPORT], [BTN_ABOUT], [BTN_VISIT], [BTN_CONTACT],
]

def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=b) for b in row] for row in MAIN_BUTTONS],
        resize_keyboard=True, input_field_placeholder="اكتب سؤالك أو اختر من القائمة…",
    )

def main_menu_i18n(lang: str) -> ReplyKeyboardMarkup:
    if lang == "en":
        rows = [["💬 New Service Request"], ["💰 Price List"], ["🌐 Create a Website"], ["🤖 AI Services"],
                ["🎨 Design & UI"], ["🛠️ Technical Support"], ["👨‍💻 About Bilal"], ["🌐 Visit Official Website"], ["📞 Contact Bilal"]]
    else:
        rows = MAIN_BUTTONS
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=b) for b in row] for row in rows],
                               resize_keyboard=True)

def inline_website() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🌐 زيارة الموقع الرسمي", url=SITE_URL)],
        [InlineKeyboardButton(text="📱 تواصل @Dejtalf", url=CONTACT_URL)],
    ])

def inline_after_answer() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 طلب خدمة جديدة", callback_data="order:start")],
        [InlineKeyboardButton(text="💰 قائمة الأسعار", callback_data="menu:prices")],
        [InlineKeyboardButton(text="🌐 الموقع الرسمي", url=SITE_URL)],
        [InlineKeyboardButton(text="📞 التواصل مع بلال", url=CONTACT_URL)],
    ])

def inline_confirm() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ تأكيد وإرسال الطلب", callback_data="order:confirm"),
         InlineKeyboardButton(text="✏️ تعديل", callback_data="order:restart")],
        [InlineKeyboardButton(text="❌ إلغاء", callback_data="order:cancel")],
    ])

def inline_services(services: list[dict]) -> InlineKeyboardMarkup:
    rows, cur = [], []
    for s in services:
        cur.append(InlineKeyboardButton(text=s["name_ar"][:40], callback_data=f"svc:{s['id']}"))
        if len(cur) == 2:
            rows.append(cur); cur = []
    if cur: rows.append(cur)
    rows.append([InlineKeyboardButton(text="✏️ اكتب اسم الخدمة بنفسك", callback_data="order:custom_service")])
    rows.append([InlineKeyboardButton(text="❌ إلغاء", callback_data="order:cancel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def inline_categories(cats: list[dict]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=f"{c['name_ar']} ({c['name_en']})", callback_data=f"cat:{c['key']}")] for c in cats]
    rows.append([InlineKeyboardButton(text="🌐 الموقع الرسمي", url=SITE_URL)])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def inline_admin_order(order_id: int, status: str = "new") -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text="✅ قبول الطلب", callback_data=f"adm:accept:{order_id}"),
         InlineKeyboardButton(text="❌ رفض الطلب", callback_data=f"adm:reject:{order_id}")],
        [InlineKeyboardButton(text="🔎 قيد المراجعة", callback_data=f"adm:review:{order_id}"),
         InlineKeyboardButton(text="📞 التواصل مع العميل", callback_data=f"adm:contact:{order_id}")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)

def inline_admin_broadcast_confirm() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ تأكيد الإرسال الجماعي", callback_data="adm:broadcast:confirm"),
         InlineKeyboardButton(text="❌ إلغاء", callback_data="adm:broadcast:cancel")],
    ])

def inline_language() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🇮🇶 العربية", callback_data="lang:ar"),
         InlineKeyboardButton(text="🇬🇧 English", callback_data="lang:en")],
    ])

def inline_order_status(order_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📞 التواصل مع بلال", url=CONTACT_URL)],
        [InlineKeyboardButton(text="🌐 الموقع الرسمي", url=SITE_URL)],
    ])
