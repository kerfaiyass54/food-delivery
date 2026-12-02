from datetime import datetime, timezone
from uuid import UUID

from elasticsearch import AsyncElasticsearch
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from app.core.security import require_resource_owner, require_role
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_session
from app.core.elasticsearch import get_elasticsearch
from app.services.movement_analytics_service import MovementAnalyticsService

router = APIRouter(prefix="/delivery-men/{delivery_man_id}/movement", tags=["movement analytics"])
service = MovementAnalyticsService()


@router.get("/overview")
async def movement_overview(delivery_man_id: int, request: Request, db: AsyncSession = Depends(get_session)):
    require_role(request, "delivery-man")
    require_resource_owner(request, "delivery_man_id", delivery_man_id)
    try:
        return await service.overview(db, delivery_man_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.post("/analyse")
async def analyse_movement(
    delivery_man_id: int,
    request: Request,
    days: int = Query(default=30, ge=1, le=180),
    db: AsyncSession = Depends(get_session),
):
    require_role(request, "delivery-man")
    require_resource_owner(request, "delivery_man_id", delivery_man_id)
    try:
        return await service.analyse(db, delivery_man_id, days)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/sessions/{session_id}/route")
async def movement_route(
    delivery_man_id: int,
    session_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_session),
):
    require_role(request, "delivery-man")
    require_resource_owner(request, "delivery_man_id", delivery_man_id)
    try:
        return await service.get_session_route(db, delivery_man_id, session_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/events")
async def search_movement_events(
    delivery_man_id: int,
    request: Request,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
    latitude: float | None = Query(default=None, ge=-90, le=90),
    longitude: float | None = Query(default=None, ge=-180, le=180),
    radius_m: int = Query(default=500, ge=1, le=50000),
    size: int = Query(default=250, ge=1, le=1000),
):
    require_role(request, "delivery-man")
    require_resource_owner(request, "delivery_man_id", delivery_man_id)
    if (latitude is None) != (longitude is None):
        raise HTTPException(status_code=422, detail="Provide both latitude and longitude for a geographic search.")
    es: AsyncElasticsearch = get_elasticsearch()
    filters: list[dict] = [{"term": {"delivery_man_id": delivery_man_id}}]
    if latitude is not None and longitude is not None:
        filters.append({
            "geo_distance": {
                "distance": f"{radius_m}m",
                "location": {"lat": latitude, "lon": longitude},
            }
        })
    time_range: dict = {}
    if from_date:
        time_range["gte"] = from_date.isoformat()
    if to_date:
        time_range["lte"] = to_date.isoformat()
    if time_range:
        filters.append({"range": {"captured_at": time_range}})
    response = await es.search(
        index=settings.elasticsearch_events_index,
        query={"bool": {"filter": filters}},
        sort=[{"captured_at": {"order": "desc"}}],
        size=size,
    )
    return {
        "items": [hit["_source"] | {"event_id": hit["_id"]} for hit in response["hits"]["hits"]],
        "total": response["hits"]["total"]["value"],
    }
