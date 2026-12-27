from __future__ import annotations
from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse, PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession
from ..db.session import get_session
from ..services.catalog import catalog

router = APIRouter(tags=["public"])

@router.get("/privacy", response_class=PlainTextResponse)
async def privacy(session: AsyncSession = Depends(get_session)):
    from ..services.catalog import get_setting
    ar = await get_setting(session, "privacy_ar", "")
    en = await get_setting(session, "privacy_en", "")
    if not ar:
        import json
        from pathlib import Path
        from ..config import settings
        try:
            snap = json.loads(Path(settings.snapshot_path).read_text(encoding="utf-8"))
            ar = snap.get("privacy_ar", ""); en = snap.get("privacy_en", "")
        except Exception:
            pass
    return f"سياسة الخصوصية — BILAL AI\n{'='*30}\n{ar}\n\nPrivacy Policy — BILAL AI\n{'='*30}\n{en}\n"

@router.get("/", response_class=HTMLResponse)
async def home(session: AsyncSession = Depends(get_session)):
    cat = await catalog(session)
    services_html = "".join(
        f'<li><b>{s["name_ar"]}</b> — {s["desc_ar"] or ""}</li>' for s in cat["services"][:12]
    )
    prices_html = "".join(
        f'<li>{p["name_ar"]}: {p["min"]:,} – {p["max"]:,} د.ع</li>' for p in cat["packages"]
    )
    return f"""<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8">
<title>BILAL AI — المساعد الذكي لبلال علي الكاتب</title>
<style>body{{font-family:system-ui,'Tajawal',sans-serif;background:#070b14;color:#e8eefc;margin:0;padding:40px;line-height:1.9}}
.wrap{{max-width:780px;margin:auto}}h1{{color:#63c5ff}}a{{color:#63c5ff}}.card{{background:#0e1626;border:1px solid #1d2c47;border-radius:16px;padding:20px;margin:16px 0}}
ul{{padding-right:20px}}</style>
<div class="wrap"><h1>BILAL AI | المساعد الذكي لبلال علي الكاتب</h1>
<p>المساعد الرسمي لبلال علي الكاتب — خدمات رقمية، أسعار، وطلب مشاريع.</p>
<div class="card"><h3>الخدمات</h3><ul>{services_html}</ul></div>
<div class="card"><h3>الأسعار (دينار عراقي)</h3><ul>{prices_html}</ul></div>
<div class="card"><h3>تواصل</h3><p>تيليجرام: <a href="https://t.me/Dejtalf">@Dejtalf</a><br>
الموقع الرسمي: <a href="https://bilal-al-harbawi-sj.app.pally.site">bilal-al-harbawi-sj.app.pally.site</a></p></div>
<p><a href="/privacy">سياسة الخصوصية</a></p></div></html>"""
