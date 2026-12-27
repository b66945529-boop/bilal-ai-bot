import os, pytest, httpx
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./data/test_http.db"
os.environ["ADMIN_USERNAME"] = "admin"
os.environ["ADMIN_PASSWORD"] = "bilal-admin-pass"
os.environ["SESSION_SECRET"] = "test-session-secret"
os.environ["BOT_TOKEN"] = ""
from app.main import app

@pytest.mark.asyncio
async def test_public_endpoints():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        r = await c.get("/health"); assert r.status_code == 200 and r.json()["ok"]
        r = await c.get("/api/catalog"); assert r.status_code == 200
        data = r.json(); assert len(data["services"]) == 44 and len(data["packages"]) == 12
        r = await c.get("/privacy"); assert r.status_code == 200 and "سياسة الخصوصية" in r.text
        r = await c.get("/"); assert r.status_code == 200 and "BILAL AI" in r.text
        r = await c.get("/admin"); assert r.status_code in (200, 303)

@pytest.mark.asyncio
async def test_admin_login_and_panel():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test", follow_redirects=True) as c:
        r = await c.get("/admin/login"); assert r.status_code == 200 and "تسجيل الدخول" in r.text
        r = await c.post("/admin/login", data={"username": "admin", "password": "wrong"})
        assert r.status_code == 401
        r = await c.post("/admin/login", data={"username": "admin", "password": "bilal-admin-pass"})
        assert r.status_code == 200 and "نظرة عامة" in r.text
        for path in ["/admin/orders", "/admin/services", "/admin/prices", "/admin/faqs", "/admin/users", "/admin/settings"]:
            r = await c.get(path); assert r.status_code == 200, path
        r = await c.post("/admin/bot/toggle"); assert r.status_code == 200
        r = await c.post("/admin/bot/toggle"); assert r.status_code == 200
