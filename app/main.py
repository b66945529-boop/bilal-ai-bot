from __future__ import annotations
"""
BILAL AI — single entrypoint.

Runs:
  • FastAPI backend + admin panel + Telegram webhook endpoint  (server:app)
  • aiogram 3 bot dispatcher on the same event loop            (webhook mode)
or, when called directly without WEBHOOK_BASE_URL, runs the bot with long polling plus the admin web panel.

Usage:
  uvicorn app.main:app --host 0.0.0.0 --port 8000
  python -m app.main           # polling mode (dev)
"""
import asyncio, logging, contextlib
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import Update

from .config import settings
from .db.session import init_db, SessionLocal
from .services.site_sync import load_snapshot
from .bot.main import build_dispatcher, set_commands
from .web.routes_admin import router as admin_router
from .web.routes_api import router as api_router
from .web.routes_public import router as public_router


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("app")

async def _sync_loop(stop_event: asyncio.Event):
    from .services.site_sync import sync_from_website
    interval = max(5, settings.site_sync_interval_minutes) * 60
    while not stop_event.is_set():
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval)
        except asyncio.TimeoutError:
            pass
        if stop_event.is_set():
            break
        try:
            async with SessionLocal() as s:
                await sync_from_website(s)
            log.info("Scheduled site sync completed")
        except Exception as e:
            log.warning("Scheduled site sync failed: %s", e)

@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    async with SessionLocal() as s:
        await load_snapshot(s)
    bot = Bot(token=settings.bot_token or "0:placeholder", default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = build_dispatcher()
    app.state.bot = bot
    app.state.dp = dp
    if settings.bot_token and settings.webhook_base_url:
        try:
            await bot.set_webhook(
                url=settings.webhook_base_url.rstrip("/") + settings.webhook_path,
                secret_token=settings.webhook_secret,
                allowed_updates=dp.resolve_used_update_types(),
            )
            await set_commands(bot)
            log.info("Webhook set: %s", settings.webhook_base_url)
        except Exception as e:
            log.warning("set_webhook failed: %s", e)
    stop_event = asyncio.Event()
    sync_task = asyncio.create_task(_sync_loop(stop_event)) if settings.site_url else None
    yield
    stop_event.set()
    if sync_task:
        sync_task.cancel()
    with contextlib.suppress(Exception):
        await bot.session.close()

app = FastAPI(title="BILAL AI Backend", lifespan=lifespan, docs_url="/api/docs", redoc_url=None)
app.include_router(public_router)
app.include_router(api_router)
app.include_router(admin_router)

@app.post(settings.webhook_path)
async def telegram_webhook(request: Request) -> dict:
    from aiogram.types import Update
    secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
    if settings.webhook_secret and secret != settings.webhook_secret:
        from fastapi.responses import JSONResponse
        return JSONResponse({"ok": False, "error": "forbidden"}, status_code=403)
    data = await request.json()
    update = Update.model_validate(data, context={"bot": app.state.bot})
    await app.state.dp.feed_update(app.state.bot, update)
    return {"ok": True}

@app.get("/health")
async def health():
    return {"ok": True, "service": "bilal-ai", "bot_configured": bool(settings.bot_token), "ai_configured": bool(settings.ai_api_key)}

def run_polling():
    from .bot.main import run_polling as _rp
    asyncio.run(_rp())

if __name__ == "__main__":
    if settings.webhook_base_url:
        import uvicorn
        uvicorn.run("app.main:app", host=settings.app_host, port=settings.app_port)
    else:
        run_polling()
