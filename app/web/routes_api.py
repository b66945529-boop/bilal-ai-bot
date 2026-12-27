from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from ..db.session import get_session
from ..services.catalog import catalog
from ..services.site_sync import sync_from_website
from ..db.models import BotSetting
from sqlalchemy import select

router = APIRouter(prefix="/api", tags=["catalog"])

@router.get("/catalog")
async def api_catalog(session: AsyncSession = Depends(get_session)):
    """Unified data source used by the website and the bot — single source of truth."""
    return await catalog(session)

@router.get("/health")
async def api_health():
    return {"ok": True}

@router.post("/sync")
async def api_sync(session: AsyncSession = Depends(get_session)):
    try:
        stats = await sync_from_website(session)
        return {"ok": True, "stats": stats}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"sync failed: {e}")
