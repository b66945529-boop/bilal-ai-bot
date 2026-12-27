import os, pytest, httpx
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./data/test_hook.db"
os.environ["WEBHOOK_SECRET"] = "s3cr3t"
from app.main import app

@pytest.mark.asyncio
async def test_webhook_rejects_bad_secret():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        r = await c.post("/webhook", json={"update_id": 1}, headers={"X-Telegram-Bot-Api-Secret-Token": "bad"})
        assert r.status_code == 403
