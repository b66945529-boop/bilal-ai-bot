from __future__ import annotations
from typing import Any
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from ..db.models import Category, Service, FAQ, Project, PricePackage, BotSetting

DEFAULT_WELCOME = """مرحباً بك في BILAL AI 👋

أنا المساعد الذكي الرسمي لبلال علي الكاتب.

أستطيع مساعدتك في التعرف على الخدمات الرقمية، والأسعار، وطلب المواقع الإلكترونية، والبرمجة، والذكاء الاصطناعي.

اختر ما تحتاج إليه من القائمة:"""

DEFAULT_ABOUT = """👨‍💻 بلال علي الكاتب

مبرمج ومهتم بالتكنولوجيا والذكاء الاصطناعي وتطوير الحلول الرقمية.
يبني المواقع والأنظمة والأدوات الرقمية، ويحوّل الأفكار إلى مشاريع تعمل.

🌐 الموقع: https://bilal-al-harbawi-sj.app.pally.site
📞 التواصل: @Dejtalf"""

async def get_setting(session: AsyncSession, key: str, default: str = "") -> str:
    row = (await session.execute(select(BotSetting).where(BotSetting.key == key))).scalars().first()
    return row.value if row else default

async def set_setting(session: AsyncSession, key: str, value: str) -> None:
    row = (await session.execute(select(BotSetting).where(BotSetting.key == key))).scalars().first()
    if row: row.value = value
    else: session.add(BotSetting(key=key, value=value))

async def catalog(session: AsyncSession) -> dict[str, Any]:
    cats = (await session.execute(select(Category).where(Category.active == True).order_by(Category.sort))).scalars().all()
    svcs = (await session.execute(select(Service).where(Service.active == True).order_by(Service.sort))).scalars().all()
    pkgs = (await session.execute(select(PricePackage).where(PricePackage.active == True).order_by(PricePackage.sort))).scalars().all()
    faqs = (await session.execute(select(FAQ).where(FAQ.active == True).order_by(FAQ.sort))).scalars().all()
    projs = (await session.execute(select(Project).order_by(Project.sort))).scalars().all()
    return {
        "categories": [{"key": c.key, "name_ar": c.name_ar, "name_en": c.name_en, "about_ar": c.about_ar, "about_en": c.about_en} for c in cats],
        "services": [{"id": s.id, "slug": s.slug, "category": s.category, "name_ar": s.name_ar, "name_en": s.name_en,
                      "desc_ar": s.desc_ar, "desc_en": s.desc_en, "keywords": s.keywords} for s in svcs],
        "packages": [{"key": p.key, "name_ar": p.name_ar, "name_en": p.name_en, "min": p.price_min, "max": p.price_max} for p in pkgs],
        "faqs": [{"q_ar": f.q_ar, "a_ar": f.a_ar, "q_en": f.q_en, "a_en": f.a_en} for f in faqs],
        "projects": [{"title": p.title, "kind_ar": p.kind_ar, "kind_en": p.kind_en, "desc_ar": p.desc_ar, "desc_en": p.desc_en, "stack": p.stack, "url": p.url} for p in projs],
    }

def fmt_price(n: int | None) -> str:
    if n is None: return "—"
    return f"{n:,}".replace(",", ",")

def prices_text(cat: dict[str, Any], lang: str = "ar") -> str:
    lines = ["💰 قائمة الأسعار (بالدينار العراقي):", ""]
    for p in cat["packages"]:
        name = p["name_ar"] if lang == "ar" else (p["name_en"] or p["name_ar"])
        lines.append(f"• {name}: {fmt_price(p['min'])} – {fmt_price(p['max'])}")
    lines += ["", "الأسعار استرشادية وتُحدَّد نهائياً بعد مراجعة الطلب."]
    return "\n".join(lines)
