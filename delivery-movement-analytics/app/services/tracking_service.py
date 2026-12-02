import logging
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.elasticsearch import get_elasticsearch
from app.models.movement import MovementAnalysis, MovementPoint, MovementSession
from app.repositories.command_context import CommandContextRepository
from app.schemas.movement import LocationPointRequest
from app.services.ai_analysis_service import analyse_patterns
from app.services.geospatial_service import calculate_route

logger = logging.getLogger(__name__)


class TrackingError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.status_code = status_code
        super().__init__(message)


class TrackingService:
    def __init__(self) -> None:
        self.commands = CommandContextRepository()

    async def start(self, db: AsyncSession, delivery_man_id: int, delivery_id: int) -> MovementSession:
        if not await self.commands.delivery_man_exists(db, delivery_man_id):
            raise TrackingError("Deliveryman profile was not found.", 404)
        delivery = await self.commands.get_assigned_delivery(db, delivery_man_id, delivery_id)
        if delivery is None:
            raise TrackingError("This delivery is not assigned to your profile.", 404)
        if str(delivery["delivery_status"]).lower() != "pending" or str(delivery["order_status"]).lower() == "cancelled":
            raise TrackingError("Tracking can only start for a pending delivery linked to an active command.", 409)

        active = await db.scalar(select(MovementSession).where(
            MovementSession.delivery_man_id == delivery_man_id,
            MovementSession.ended_at.is_(None),
        ))
        if active is not None:
            raise TrackingError("Stop your current tracking session before starting another.", 409)

        movement = MovementSession(delivery_man_id=delivery_man_id, delivery_id=delivery_id)
        db.add(movement)
        try:
            await db.commit()
        except IntegrityError as error:
            await db.rollback()
            raise TrackingError("Another tracking session was started. Stop it before trying again.", 409) from error
        await db.refresh(movement)
        return movement

    async def record_point(
        self, db: AsyncSession, delivery_man_id: int, session_id: UUID, payload: LocationPointRequest
    ) -> dict:
        movement = await db.scalar(
            select(MovementSession).where(MovementSession.id == session_id).with_for_update()
        )
        if movement is None or movement.delivery_man_id != delivery_man_id:
            raise TrackingError("Tracking session was not found for this deliveryman.", 404)
        if movement.ended_at is not None:
            raise TrackingError("This tracking session is already closed.", 409)
        if payload.accuracy_m > settings.max_gps_accuracy_meters:
            raise TrackingError(
                f"GPS accuracy is too low. Waiting for a reading within {settings.max_gps_accuracy_meters:.0f} metres.",
                422,
            )

        captured_at = payload.captured_at
        if captured_at.tzinfo is None:
            raise TrackingError("captured_at must include a timezone.", 422)
        now = datetime.now(timezone.utc)
        age_seconds = (now - captured_at.astimezone(timezone.utc)).total_seconds()
        if age_seconds < -60 or age_seconds > settings.max_point_age_seconds:
            raise TrackingError("The GPS reading is outside the accepted time window.", 422)
        if captured_at.astimezone(timezone.utc) < movement.started_at:
            raise TrackingError("The GPS reading predates this tracking session.", 422)

        latest = await db.scalar(
            select(MovementPoint)
            .where(MovementPoint.session_id == session_id)
            .order_by(MovementPoint.captured_at.desc())
            .limit(1)
        )
        if latest and (captured_at - latest.captured_at).total_seconds() < settings.min_point_interval_seconds:
            return {"accepted": False, "reason": "rate_limited"}

        point = MovementPoint(
            session_id=session_id,
            delivery_man_id=delivery_man_id,
            delivery_id=movement.delivery_id,
            captured_at=captured_at.astimezone(timezone.utc),
            latitude=payload.latitude,
            longitude=payload.longitude,
            accuracy_m=payload.accuracy_m,
            speed_mps=payload.speed_mps,
            heading_deg=payload.heading_deg,
        )
        db.add(point)
        await db.commit()
        await db.refresh(point)

        try:
            await get_elasticsearch().index(
                index=settings.elasticsearch_events_index,
                id=str(point.id),
                document={
                    "session_id": str(session_id),
                    "delivery_man_id": delivery_man_id,
                    "delivery_id": movement.delivery_id,
                    "captured_at": point.captured_at.isoformat(),
                    "location": {"lat": point.latitude, "lon": point.longitude},
                    "accuracy_m": point.accuracy_m,
                    "speed_mps": point.speed_mps,
                    "heading_deg": point.heading_deg,
                },
            )
        except Exception:
            logger.exception("Could not index movement event %s in Elasticsearch", point.id)

        return {"accepted": True, "point_id": str(point.id)}

    async def stop(self, db: AsyncSession, delivery_man_id: int, session_id: UUID) -> dict:
        movement = await db.scalar(
            select(MovementSession).where(MovementSession.id == session_id).with_for_update()
        )
        if movement is None or movement.delivery_man_id != delivery_man_id:
            raise TrackingError("Tracking session was not found for this deliveryman.", 404)
        if movement.ended_at is not None:
            raise TrackingError("This tracking session is already closed.", 409)

        movement.ended_at = datetime.now(timezone.utc)
        movement.status = "completed"
        result = await db.execute(
            select(MovementPoint).where(MovementPoint.session_id == session_id)
            .order_by(MovementPoint.captured_at.asc())
        )
        points = [
            {
                "captured_at": item.captured_at,
                "latitude": item.latitude,
                "longitude": item.longitude,
                "accuracy_m": item.accuracy_m,
                "speed_mps": item.speed_mps,
            }
            for item in result.scalars().all()
        ]
        metrics, route_and_segments = calculate_route(points)
        route = route_and_segments
        segments = []
        if len(points) > 1:
            for previous, current in zip(points, points[1:]):
                from pyproj import Geod
                _, _, distance = Geod(ellps="WGS84").inv(
                    previous["longitude"], previous["latitude"],
                    current["longitude"], current["latitude"],
                )
                elapsed = max(0.0, (current["captured_at"] - previous["captured_at"]).total_seconds())
                segments.append({
                    "captured_at": current["captured_at"].isoformat(),
                    "distance_m": float(distance),
                    "duration_seconds": elapsed,
                    "speed_kmh": float(distance) / elapsed * 3.6 if elapsed else 0.0,
                })
        anomalies, insights = analyse_patterns(points, segments, metrics)
        analysis = MovementAnalysis(
            delivery_man_id=delivery_man_id,
            period_start=movement.started_at,
            period_end=movement.ended_at,
            metrics=metrics,
            anomalies=anomalies,
            route=route,
            insights=insights,
        )
        db.add(analysis)
        await db.commit()
        await db.refresh(analysis)

        try:
            await get_elasticsearch().index(
                index=settings.elasticsearch_analyses_index,
                id=str(analysis.id),
                document={
                    "delivery_man_id": delivery_man_id,
                    "created_at": analysis.created_at.isoformat(),
                    "period_start": movement.started_at.isoformat(),
                    "period_end": movement.ended_at.isoformat(),
                    "route": route,
                    "metrics": metrics,
                    "anomalies": anomalies,
                },
            )
        except Exception:
            logger.exception("Could not index completed movement analysis in Elasticsearch")

        return {
            "session_id": str(session_id),
            "delivery_id": movement.delivery_id,
            "started_at": movement.started_at.isoformat(),
            "ended_at": movement.ended_at.isoformat(),
            "metrics": metrics,
            "route": route,
            "anomalies": anomalies,
            "insights": insights,
            "analysis_id": str(analysis.id),
        }
