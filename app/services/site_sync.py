from __future__ import annotations
import json, logging, re, time
from pathlib import Path
from typing import Any
import httpx
from sqlalchemy import select, delete, update
from sqlalchemy.ext.asyncio import AsyncSession
from ..config import settings
from ..db.models import Category, Service, FAQ, Project, PricePackage, BotSetting

log = logging.getLogger("site_sync")

def _grab_array(html: str, name: str) -> str:
    i = html.find("var " + name)
    if i < 0: raise ValueError(f"{name} not found")
    i = html.find("[", i)
    depth = 0; instr = None; esc = False
    for j in range(i, len(html)):
        ch = html[j]
        if instr:
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == instr: instr = None
            continue
        if ch in "\"'": instr = ch; continue
        if ch == "[": depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0: return html[i:j+1]
    raise ValueError(f"unterminated {name}")

def _js_to_json(s: str) -> Any:
    s = re.sub(r'([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', s)
    s = re.sub(r",\s*\]", "]", s); s = re.sub(r",\s*\}", "}", s)
    return json.loads(s)

def parse_site_html(html: str) -> dict[str, Any]:
    out: dict[str, Any] = {}
    try:
        out["categories"] = _js_to_json(_grab_array(html, "BD_CATS"))
        out["services"] = _js_to_json(_grab_array(html, "BD_SERVICES"))
    except Exception as e:
        log.warning("categories/services parse failed: %s", e)
    faqs = []
    for m in re.finditer(r'<summary[^>]*data-i18n="faq(\d+)q"[^>]*>(.*?)</summary><p[^>]*>(.*?)</p>', html):
        faqs.append({"n": int(m.group(1)), "q_ar": m.group(2).strip(), "a_ar": m.group(3).strip()})
    out["faqs"] = faqs
    title = re.search(r"<title>(.*?)</title>", html)
    if title: out["title"] = title.group(1).strip()
    return out

async def fetch_site(url: str | None = None, timeout: float = 20.0) -> str:
    url = url or settings.site_url
    headers = {"User-Agent": "BilalAI-Bot/1.0 (+site-sync)"}
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers=headers) as c:
        r = await c.get(url)
        r.raise_for_status()
        return r.text

async def load_snapshot(session: AsyncSession) -> dict[str, Any]:
    """Seed DB from bundled snapshot the first time (or when DB is empty)."""
    path = Path(settings.snapshot_path)
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    existing = (await session.execute(select(Service).limit(1))).scalars().first()
    if existing is None:
        await _apply_payload(session, data, source="snapshot")
        await session.commit()
    return data

async def _apply_payload(session: AsyncSession, data: dict[str, Any], source: str) -> dict[str, int]:
    stats = {"categories": 0, "services": 0, "faqs": 0, "packages": 0, "projects": 0}

    for i, c in enumerate(data.get("categories") or [], 1):
        row = (await session.execute(select(Category).where(Category.key == c["k"]))).scalars().first()
        if not row:
            row = Category(key=c["k"])
            session.add(row)
        row.name_ar = c.get("ar", c["k"]); row.name_en = c.get("en", c["k"])
        row.about_ar = c.get("aboutAr"); row.about_en = c.get("aboutEn"); row.sort = i
        stats["categories"] += 1

    for i, s in enumerate(data.get("services") or [], 1):
        slug = s.get("slug") or f"svc-{i:02d}"
        name_ar = s.get("ar") or s.get("name_ar") or ""
        name_en = s.get("en") or s.get("name_en") or ""
        row = (await session.execute(select(Service).where(Service.slug == slug))).scalars().first()
        if not row and name_ar:
            row = (await session.execute(select(Service).where(Service.name_ar == name_ar))).scalars().first()
        if not row:
            row = Service(slug=slug); session.add(row)
        row.slug = slug
        row.category = s.get("c") or s.get("category") or "tech"
        row.name_ar = name_ar
        row.name_en = name_en
        row.desc_ar = s.get("dar") or s.get("desc_ar")
        row.desc_en = s.get("den") or s.get("desc_en")
        row.keywords = s.get("kw") or s.get("keywords")
        row.sort = i
        stats["services"] += 1

    for f in data.get("faqs") or []:
        q = f.get("q_ar") or f.get("q")
        if not q: continue
        row = (await session.execute(select(FAQ).where(FAQ.q_ar == q))).scalars().first()
        if not row:
            row = FAQ(q_ar=q); session.add(row)
        row.a_ar = f.get("a_ar") or f.get("a") or ""
        row.q_en = f.get("q_en") or ""; row.a_en = f.get("a_en") or ""
        row.sort = f.get("sort") or f.get("n") or 0
        stats["faqs"] += 1

    for i, p in enumerate(data.get("packages") or [], 1):
        row = (await session.execute(select(PricePackage).where(PricePackage.key == p["key"]))).scalars().first()
        if not row:
            row = PricePackage(key=p["key"]); session.add(row)
        row.name_ar = p.get("name_ar", p["key"]); row.name_en = p.get("name_en", p["key"])
        row.price_min = p.get("min", p.get("price_min")); row.price_max = p.get("max", p.get("price_max"))
        row.sort = i
        stats["packages"] += 1

    for i, p in enumerate(data.get("projects") or [], 1):
        row = (await session.execute(select(Project).where(Project.title == p["title"]))).scalars().first()
        if not row:
            row = Project(title=p["title"]); session.add(row)
        row.kind_ar = p.get("kind_ar"); row.kind_en = p.get("kind_en")
        row.desc_ar = p.get("desc_ar"); row.desc_en = p.get("desc_en")
        row.stack = p.get("stack") or []; row.url = p.get("url"); row.sort = i
        stats["projects"] += 1

    await session.execute(update(BotSetting).where(BotSetting.key == "catalog_source").values(value=source)) if \
        (await session.execute(select(BotSetting).where(BotSetting.key == "catalog_source"))).scalars().first() else None
    return stats

async def sync_from_website(session: AsyncSession, url: str | None = None) -> dict[str, Any]:
    """Fetch the live website, parse it and merge into DB. Site is the source of truth for services/FAQ."""
    html = await fetch_site(url)
    parsed = parse_site_html(html)
    if not parsed.get("services"):
        raise ValueError("no services parsed from website")
    stats = await _apply_payload(session, parsed, source="website")
    changed = await session.execute(
        update(BotSetting).where(BotSetting.key == "catalog_sync_status").values(value=json.dumps({**stats, "ts": int(time.time())}))
    )
    setting = (await session.execute(select(BotSetting).where(BotSetting.key == "catalog_sync_status"))).scalars().first()
    if setting is None:
        session.add(BotSetting(key="catalog_sync_status", value=json.dumps({**stats, "ts": int(time.time())})))
    else:
        setting.value = json.dumps({**stats, "ts": int(time.time())})
    await session.commit()
    return stats
