from __future__ import annotations
import asyncio, logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiogram.webhook.aiohttp_server import setup_application
from aiogram.webhook.aiohttp_server import SimpleRequestHandler
from aiohttp import web
from ..config import settings
from ..db.session import SessionLocal, init_db
from ..services.site_sync import load_snapshot
from .middleware import DbSessionMiddleware, AccessMiddleware
from .handlers import common, orders, admin, chat

log = logging.getLogger("bot")

def build_dispatcher(reload: bool = False) -> Dispatcher:
    global common, orders, admin, chat
    if reload:
        import importlib
        common = importlib.reload(common); orders = importlib.reload(orders)
        admin = importlib.reload(admin); chat = importlib.reload(chat)
    dp = Dispatcher(storage=MemoryStorage())
    dp.message.middleware(DbSessionMiddleware())
    dp.callback_query.middleware(DbSessionMiddleware())
    dp.message.middleware(AccessMiddleware())
    dp.callback_query.middleware(AccessMiddleware())
    dp.include_router(admin.router)
    dp.include_router(orders.router)
    dp.include_router(common.router)
    dp.include_router(chat.router)
    return dp

async def set_commands(bot: Bot) -> None:
    from aiogram.types import BotCommand
    await bot.set_my_commands([
        BotCommand(command="start", description="بدء البوت"),
        BotCommand(command="help", description="المساعدة"),
        BotCommand(command="services", description="الخدمات"),
        BotCommand(command="prices", description="الأسعار"),
        BotCommand(command="order", description="طلب خدمة"),
        BotCommand(command="contact", description="التواصل"),
        BotCommand(command="about", description="معلومات عن بلال"),
        BotCommand(command="cancel", description="إلغاء العملية"),
        BotCommand(command="language", description="تغيير اللغة"),
    ])

async def run_polling() -> None:
    bot = Bot(token=settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = build_dispatcher()
    async with SessionLocal() as s:
        await load_snapshot(s)
    await set_commands(bot)
    await dp.start_polling(bot)

def create_webhook_app() -> web.Application:
    bot = Bot(token=settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = build_dispatcher()
    app = web.Application()
    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=settings.webhook_secret).register(app, path=settings.webhook_path)
    setup_application(app, dp, bot=bot)
    return app

async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    await init_db()
    async with SessionLocal() as s:
        await load_snapshot(s)
    if settings.webhook_base_url:
        from aiogram.types import WebhookInfo
        bot = Bot(token=settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
        await bot.set_webhook(
            url=settings.webhook_base_url.rstrip("/") + settings.webhook_path,
            secret_token=settings.webhook_secret,
        )
        app = web.Application()
        SimpleRequestHandler(dispatcher=build_dispatcher(), bot=bot, secret_token=settings.webhook_secret).register(app, path=settings.webhook_path)
        web.run_app(app, host=settings.app_host, port=settings.app_port)
    else:
        await run_polling()

if __name__ == "__main__":
    asyncio.run(main())
