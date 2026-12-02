from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from app.core.security import require_resource_owner, require_role
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.schemas.movement import LocationPointRequest, StartSessionRequest
from app.services.tracking_service import TrackingError, TrackingService

router = APIRouter(prefix="/delivery-men/{delivery_man_id}/tracking", tags=["tracking"])
service = TrackingService()


def _raise_tracking_error(error: TrackingError) -> None:
    raise HTTPException(status_code=error.status_code, detail=str(error))


@router.post("/sessions", status_code=201)
async def start_tracking(
    delivery_man_id: int,
    payload: StartSessionRequest,
    request: Request,
    db: AsyncSession = Depends(get_session),
):
    require_role(request, "delivery-man")
    require_resource_owner(request, "delivery_man_id", delivery_man_id)
    try:
        movement = await service.start(db, delivery_man_id, payload.delivery_id)
        return {
            "id": str(movement.id),
            "delivery_id": movement.delivery_id,
            "started_at": movement.started_at.isoformat(),
            "status": movement.status,
        }
    except TrackingError as error:
        _raise_tracking_error(error)


@router.post("/sessions/{session_id}/points", status_code=202)
async def record_point(
    delivery_man_id: int,
    session_id: UUID,
    payload: LocationPointRequest,
    request: Request,
    db: AsyncSession = Depends(get_session),
):
    require_role(request, "delivery-man")
    require_resource_owner(request, "delivery_man_id", delivery_man_id)
    try:
        return await service.record_point(db, delivery_man_id, session_id, payload)
    except TrackingError as error:
        _raise_tracking_error(error)


@router.post("/sessions/{session_id}/stop")
async def stop_tracking(
    delivery_man_id: int,
    session_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_session),
):
    require_role(request, "delivery-man")
    require_resource_owner(request, "delivery_man_id", delivery_man_id)
    try:
        return await service.stop(db, delivery_man_id, session_id)
    except TrackingError as error:
        _raise_tracking_error(error)
