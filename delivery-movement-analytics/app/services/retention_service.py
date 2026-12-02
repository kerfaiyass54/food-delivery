from datetime import datetime, timedelta, timezone

from sqlalchemy import delete

from app.core.config import settings
from app.core.database import SessionFactory
from app.core.elasticsearch import get_elasticsearch
from app.models.movement import MovementAnalysis, MovementPoint, MovementSession


async def purge_expired_movement_data() -> dict[str, int]:
    cutoff = datetime.now(timezone.utc) - timedelta(days=settings.gps_retention_days)
    async with SessionFactory() as db:
        points = await db.execute(delete(MovementPoint).where(MovementPoint.captured_at < cutoff))
        analyses = await db.execute(delete(MovementAnalysis).where(MovementAnalysis.period_start < cutoff))
        sessions = await db.execute(
            delete(MovementSession).where(
                MovementSession.started_at < cutoff,
                MovementSession.ended_at.is_not(None),
            )
        )
        await db.commit()

    es = get_elasticsearch()
    event_result = await es.delete_by_query(
        index=settings.elasticsearch_events_index,
        query={"range": {"captured_at": {"lt": cutoff.isoformat()}}},
        conflicts="proceed",
        refresh=True,
    )
    analysis_result = await es.delete_by_query(
        index=settings.elasticsearch_analyses_index,
        query={"range": {"period_start": {"lt": cutoff.isoformat()}}},
        conflicts="proceed",
        refresh=True,
    )
    return {
        "postgres_points": points.rowcount or 0,
        "postgres_analyses": analyses.rowcount or 0,
        "postgres_sessions": sessions.rowcount or 0,
        "elasticsearch_events": event_result.get("deleted", 0),
        "elasticsearch_analyses": analysis_result.get("deleted", 0),
    }
