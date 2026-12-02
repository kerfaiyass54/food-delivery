from fastapi import APIRouter
from sqlalchemy import text

from app.core.database import SessionFactory
from app.core.elasticsearch import get_elasticsearch

router = APIRouter(tags=["health"])


@router.get("/health")
async def health():
    async with SessionFactory() as db:
        await db.execute(text("SELECT 1"))
    es_ok = await get_elasticsearch().ping()
    return {"status": "ok" if es_ok else "degraded", "postgresql": "ok", "elasticsearch": "ok" if es_ok else "unavailable"}
