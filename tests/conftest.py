import asyncio, importlib, os, sys
import pytest, pytest_asyncio
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./data/test_bilal.db")
os.environ.setdefault("ADMIN_USERNAME", "admin")
os.environ.setdefault("ADMIN_PASSWORD", "bilal-admin-pass")
os.environ.setdefault("SESSION_SECRET", "test-session-secret")
os.environ.setdefault("ADMIN_IDS", "777")
os.environ.setdefault("BOT_TOKEN", "")
os.environ.setdefault("WEBHOOK_SECRET", "test-secret")

@pytest_asyncio.fixture(scope="function")
async def db():
    from app.db.session import engine, init_db
    from app.db.models import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    from app.db.session import SessionLocal
    from app.services.site_sync import load_snapshot
    async with SessionLocal() as s:
        await load_snapshot(s)
        await s.commit()
    async with SessionLocal() as s:
        yield s
