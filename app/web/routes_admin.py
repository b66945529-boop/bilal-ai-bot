from __future__ import annotations
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from pathlib import Path

from ..db.session import get_session
from ..db.models import (User, Order, Service, PricePackage, FAQ, BotSetting, AdminUser, BannedUser, Broadcast, Category, Project)
from ..services.orders import order_stats, STATUS_LABELS
from ..services.catalog import catalog, set_setting, get_setting
from ..services.site_sync import sync_from_website
from ..config import settings
from .auth import verify_password, make_session, read_session, hash_password

router = APIRouter(prefix="/admin", tags=["admin"])
tpl = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
tpl.env.filters["money"] = lambda v: f"{v:,}" if isinstance(v, int) else "—"

def current_admin(request: Request) -> str | None:
    return read_session(request.cookies.get("bilal_admin"))

def require_admin(request: Request) -> str:
    u = current_admin(request)
    if not u:
        raise HTTPException(status_code=303, headers={"Location": "/admin/login"})
    return u

@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return tpl.TemplateResponse(request, "login.html", {"error": None})

@router.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...), session: AsyncSession = Depends(get_session)):
    ok = False
    if username == settings.admin_username and password == settings.admin_password:
        ok = True
    else:
        row = (await session.execute(select(AdminUser).where(AdminUser.username == username))).scalars().first()
        if row and verify_password(password, row.password_hash):
            ok = True
            row.last_login_at = datetime.now(timezone.utc)
    if not ok:
        return tpl.TemplateResponse(request, "login.html", {"error": "بيانات الدخول غير صحيحة"}, status_code=401)
    resp = RedirectResponse("/admin", status_code=303)
    resp.set_cookie("bilal_admin", make_session(username), httponly=True, samesite="lax", max_age=60*60*12)
    return resp

@router.get("/logout")
async def logout():
    resp = RedirectResponse("/admin/login", status_code=303)
    resp.delete_cookie("bilal_admin")
    return resp

@router.get("", response_class=HTMLResponse)
async def dashboard(request: Request, session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    st = await order_stats(session)
    users = (await session.execute(select(func.count(User.id)))).scalar() or 0
    convs = (await session.execute(select(func.count(User.id)).where(User.msg_count > 0))).scalar() or 0
    recent = (await session.execute(select(Order).order_by(Order.id.desc()).limit(8))).scalars().all()
    enabled = (await get_setting(session, "bot_enabled", "true")).lower() != "false"
    return tpl.TemplateResponse(request, "dashboard.html", {
        "admin": current_admin(request), "stats": st, "users": users, "convs": convs,
        "recent": recent, "bot_enabled": enabled, "status_labels": STATUS_LABELS,
    })

@router.post("/bot/toggle")
async def toggle_bot(request: Request, session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    cur = (await get_setting(session, "bot_enabled", "true")).lower() != "false"
    await set_setting(session, "bot_enabled", "false" if cur else "true")
    await session.commit()
    return RedirectResponse("/admin", status_code=303)

# ---------- Prices ----------
@router.get("/prices", response_class=HTMLResponse)
async def admin_prices(request: Request, session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    pkgs = (await session.execute(select(PricePackage).order_by(PricePackage.sort))).scalars().all()
    return tpl.TemplateResponse(request, "prices.html", {"admin": current_admin(request), "packages": pkgs})

@router.post("/prices/{pid}")
async def update_price(pid: int, request: Request, name_ar: str = Form(...), name_en: str = Form(""),
                       price_min: int = Form(0), price_max: int = Form(0), active: str | None = Form(None),
                       session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    row = await session.get(PricePackage, pid)
    if row:
        row.name_ar = name_ar; row.name_en = name_en; row.price_min = price_min; row.price_max = price_max
        row.active = bool(active == "on")
        await session.commit()
    return RedirectResponse("/admin/prices", status_code=303)

@router.post("/prices/add")
async def add_price(request: Request, key: str = Form(...), name_ar: str = Form(...), name_en: str = Form(""),
                    price_min: int = Form(0), price_max: int = Form(0), session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    session.add(PricePackage(key=key.strip()[:48], name_ar=name_ar, name_en=name_en, price_min=price_min, price_max=price_max, sort=99))
    await session.commit()
    return RedirectResponse("/admin/prices", status_code=303)

# ---------- Services ----------
@router.get("/services", response_class=HTMLResponse)
async def admin_services(request: Request, session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    svcs = (await session.execute(select(Service).order_by(Service.sort))).scalars().all()
    return tpl.TemplateResponse(request, "services.html", {"admin": current_admin(request), "services": svcs})

@router.post("/services/add")
async def add_service(request: Request, name_ar: str = Form(...), name_en: str = Form(""), category: str = Form("tech"),
                      desc_ar: str = Form(""), session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    n = (await session.execute(select(func.count(Service.id)))).scalar() or 0
    session.add(Service(slug=f"svc-custom-{n+1}", category=category, name_ar=name_ar, name_en=name_en, desc_ar=desc_ar, sort=999))
    await session.commit()
    return RedirectResponse("/admin/services", status_code=303)

@router.post("/services/{sid}/toggle")
async def toggle_service(sid: int, request: Request, session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    row = await session.get(Service, sid)
    if row: row.active = not row.active; await session.commit()
    return RedirectResponse("/admin/services", status_code=303)

@router.post("/services/{sid}/delete")
async def delete_service(sid: int, request: Request, session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    row = await session.get(Service, sid)
    if row: await session.delete(row); await session.commit()
    return RedirectResponse("/admin/services", status_code=303)

# ---------- FAQ ----------
@router.get("/faqs", response_class=HTMLResponse)
async def admin_faqs(request: Request, session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    faqs = (await session.execute(select(FAQ).order_by(FAQ.sort))).scalars().all()
    return tpl.TemplateResponse(request, "faqs.html", {"admin": current_admin(request), "faqs": faqs})

@router.post("/faqs/add")
async def add_faq(request: Request, q_ar: str = Form(...), a_ar: str = Form(...), session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    session.add(FAQ(q_ar=q_ar, a_ar=a_ar, sort=99))
    await session.commit()
    return RedirectResponse("/admin/faqs", status_code=303)

@router.post("/faqs/{fid}/delete")
async def delete_faq(fid: int, request: Request, session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    row = await session.get(FAQ, fid)
    if row: await session.delete(row); await session.commit()
    return RedirectResponse("/admin/faqs", status_code=303)

# ---------- Settings ----------
@router.get("/settings", response_class=HTMLResponse)
async def admin_settings(request: Request, session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    vals = {k: await get_setting(session, k, "") for k in ("welcome", "welcome_ar", "welcome_en", "about", "save_history")}
    if not vals["welcome"]:
        from ..services.catalog import DEFAULT_WELCOME
        vals["welcome"] = DEFAULT_WELCOME
    return tpl.TemplateResponse(request, "settings.html", {"admin": current_admin(request), "vals": vals})

@router.post("/settings")
async def save_settings(request: Request, welcome: str = Form(""), about: str = Form(""),
                        save_history: str | None = Form(None), session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    await set_setting(session, "welcome", welcome)
    await set_setting(session, "about", about)
    await set_setting(session, "save_history", "true" if save_history == "on" else "false")
    await session.commit()
    return RedirectResponse("/admin/settings", status_code=303)

@router.post("/sync")
async def admin_sync(request: Request, session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    try:
        await sync_from_website(session)
    except Exception:
        pass
    return RedirectResponse("/admin", status_code=303)

# ---------- Orders ----------
@router.get("/orders", response_class=HTMLResponse)
async def admin_orders(request: Request, session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    rows = (await session.execute(select(Order).order_by(Order.id.desc()).limit(200))).scalars().all()
    return tpl.TemplateResponse(request, "orders.html", {"admin": current_admin(request), "orders": rows, "labels": STATUS_LABELS})

@router.post("/orders/{oid}/status")
async def update_order_status(oid: int, request: Request, status: str = Form(...), session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    row = await session.get(Order, oid)
    if row and status in ("new", "reviewing", "accepted", "rejected"):
        row.status = status
        await session.commit()
    return RedirectResponse("/admin/orders", status_code=303)

# ---------- Users / bans ----------
@router.get("/users", response_class=HTMLResponse)
async def admin_users(request: Request, session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    users = (await session.execute(select(User).order_by(User.id.desc()).limit(200))).scalars().all()
    return tpl.TemplateResponse(request, "users.html", {"admin": current_admin(request), "users": users})

@router.post("/users/{uid}/ban")
async def ban_user(uid: int, request: Request, session: AsyncSession = Depends(get_session)):
    if not current_admin(request): return RedirectResponse("/admin/login", status_code=303)
    u = await session.get(User, uid)
    if u:
        u.is_banned = not u.is_banned
        if u.is_banned:
            if not (await session.execute(select(BannedUser).where(BannedUser.tg_id == u.tg_id))).scalars().first():
                session.add(BannedUser(tg_id=u.tg_id, reason="admin panel"))
        else:
            b = (await session.execute(select(BannedUser).where(BannedUser.tg_id == u.tg_id))).scalars().first()
            if b: await session.delete(b)
        await session.commit()
    return RedirectResponse("/admin/users", status_code=303)
