from collections import defaultdict
from datetime import datetime, timedelta, timezone
from uuid import UUID

from pyproj import Geod
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.elasticsearch import get_elasticsearch
from app.models.movement import MovementAnalysis, MovementPoint, MovementSession
from app.repositories.command_context import CommandContextRepository
from app.services.ai_analysis_service import analyse_segment_samples
from app.services.geospatial_service import calculate_route


class MovementAnalyticsService:
    def __init__(self) -> None:
        self.commands = CommandContextRepository()

    async def overview(self, db: AsyncSession, delivery_man_id: int) -> dict:
        if not await self.commands.delivery_man_exists(db, delivery_man_id):
            raise ValueError("Deliveryman profile was not found.")
        assignments = await self.commands.get_assignments(db, delivery_man_id)
        sessions_result = await db.execute(
            select(MovementSession)
            .where(MovementSession.delivery_man_id == delivery_man_id)
            .order_by(MovementSession.started_at.desc())
            .limit(50)
        )
        sessions = sessions_result.scalars().all()
        session_ids = [item.id for item in sessions]
        points_result = await db.execute(
            select(MovementPoint)
            .where(MovementPoint.session_id.in_(session_ids))
            .order_by(MovementPoint.captured_at.asc())
        ) if session_ids else None
        points_by_session: dict[UUID, list[dict]] = {item.id: [] for item in sessions}
        if points_result is not None:
            for point in points_result.scalars().all():
                points_by_session[point.session_id].append({
                    "captured_at": point.captured_at,
                    "latitude": point.latitude,
                    "longitude": point.longitude,
                    "accuracy_m": point.accuracy_m,
                    "speed_mps": point.speed_mps,
                })

        session_cards = []
        total_distance = active_minutes = idle_minutes = speed_weighted = 0.0
        total_stops = 0
        latest_route = None
        session_count_by_delivery: dict[int, int] = {}
        for movement in sessions:
            metrics, route = calculate_route(points_by_session[movement.id])
            session_count_by_delivery[movement.delivery_id] = session_count_by_delivery.get(movement.delivery_id, 0) + 1
            total_distance += metrics["path_distance_km"]
            active_minutes += metrics["active_duration_minutes"]
            idle_minutes += metrics["idle_duration_minutes"]
            speed_weighted += metrics["average_speed_kmh"] * metrics["active_duration_minutes"]
            total_stops += metrics["stop_count"]
            if latest_route is None and route:
                latest_route = {
                    "session_id": str(movement.id),
                    "delivery_id": movement.delivery_id,
                    "geojson": route,
                    "metrics": metrics,
                }
            session_cards.append({
                "id": str(movement.id),
                "delivery_id": movement.delivery_id,
                "started_at": movement.started_at.isoformat(),
                "ended_at": movement.ended_at.isoformat() if movement.ended_at else None,
                "status": movement.status,
                "metrics": metrics,
                "route": route,
            })

        assignment_cards = [
            {
                "delivery_id": row["delivery_id"],
                "order_id": row["order_id"],
                "delivery_status": str(row["delivery_status"]),
                "order_status": str(row["order_status"]),
                "delivery_date": row["delivery_date"].isoformat(),
                "order_time": str(row["order_time"]),
                "order_total": float(row["order_total"]),
                "movement_sessions": session_count_by_delivery.get(row["delivery_id"], 0),
            }
            for row in assignments
        ]
        active_assignments = sum(1 for row in assignments if str(row["delivery_status"]).lower() == "pending")
        completed_assignments = sum(1 for row in assignments if str(row["delivery_status"]).lower() == "done")
        return {
            "delivery_man_id": delivery_man_id,
            "assignment_count": len(assignments),
            "active_assignments": active_assignments,
            "completed_assignments": completed_assignments,
            "recorded_sessions": len(sessions),
            "total_distance_km": round(total_distance, 2),
            "average_speed_kmh": round(speed_weighted / active_minutes, 2) if active_minutes else 0.0,
            "total_active_minutes": round(active_minutes, 1),
            "total_idle_minutes": round(idle_minutes, 1),
            "total_stops": total_stops,
            "assignments": assignment_cards,
            "recent_sessions": session_cards,
            "latest_route": latest_route,
        }

    async def analyse(self, db: AsyncSession, delivery_man_id: int, days: int = 30) -> dict:
        if days > settings.gps_retention_days:
            raise ValueError(f"Analysis window cannot exceed the configured {settings.gps_retention_days}-day GPS retention period.")
        if not await self.commands.delivery_man_exists(db, delivery_man_id):
            raise ValueError("Deliveryman profile was not found.")
        period_end = datetime.now(timezone.utc)
        period_start = period_end - timedelta(days=days)
        result = await db.execute(
            select(MovementPoint)
            .where(
                MovementPoint.delivery_man_id == delivery_man_id,
                MovementPoint.captured_at >= period_start,
                MovementPoint.captured_at <= period_end,
            )
            .order_by(MovementPoint.captured_at.asc())
        )
        grouped: dict[UUID, list[dict]] = defaultdict(list)
        for item in result.scalars().all():
            grouped[item.session_id].append({
                "captured_at": item.captured_at,
                "latitude": item.latitude,
                "longitude": item.longitude,
                "accuracy_m": item.accuracy_m,
                "speed_mps": item.speed_mps,
            })
        if not grouped:
            raise ValueError("There is no GPS history in this period yet. Record a delivery journey first.")

        geod = Geod(ellps="WGS84")
        aggregate_distance = aggregate_straight = active_minutes = idle_minutes = speed_weighted = 0.0
        max_speed = 0.0
        total_stops = total_points = 0
        all_segment_samples: list[dict] = []
        latest_route = None
        latest_timestamp: datetime | None = None

        for session_id, points in grouped.items():
            points.sort(key=lambda point: point["captured_at"])
            if len(points) < 2:
                continue
            metrics, route = calculate_route(points)
            aggregate_distance += metrics["path_distance_km"]
            aggregate_straight += metrics["straight_distance_km"]
            active_minutes += metrics["active_duration_minutes"]
            idle_minutes += metrics["idle_duration_minutes"]
            speed_weighted += metrics["average_speed_kmh"] * metrics["active_duration_minutes"]
            max_speed = max(max_speed, metrics["max_speed_kmh"])
            total_stops += metrics["stop_count"]
            total_points += metrics["point_count"]

            segments = []
            for previous, current in zip(points, points[1:]):
                _, _, distance = geod.inv(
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
            all_segment_samples.extend({
                **segment,
                "accuracy_m": points[index + 1]["accuracy_m"],
                "session_id": str(session_id),
            } for index, segment in enumerate(segments))
            if latest_timestamp is None or points[-1]["captured_at"] > latest_timestamp:
                latest_timestamp = points[-1]["captured_at"]
                latest_route = route

        if total_points < 2:
            raise ValueError("At least two valid GPS points are needed for analysis.")

        aggregate_metrics = {
            "session_count": len(grouped),
            "point_count": total_points,
            "path_distance_km": round(aggregate_distance, 3),
            "straight_distance_km": round(aggregate_straight, 3),
            "average_speed_kmh": round(speed_weighted / active_minutes, 2) if active_minutes else 0.0,
            "max_speed_kmh": round(max_speed, 2),
            "active_duration_minutes": round(active_minutes, 2),
            "idle_duration_minutes": round(idle_minutes, 2),
            "stop_count": total_stops,
            "route_efficiency_pct": round(min(100.0, aggregate_straight / aggregate_distance * 100.0), 2)
                if aggregate_distance else 0.0,
        }
        anomalies, insights = analyse_segment_samples(all_segment_samples, aggregate_metrics)
        analysis = MovementAnalysis(
            delivery_man_id=delivery_man_id,
            period_start=period_start,
            period_end=period_end,
            metrics=aggregate_metrics,
            anomalies=anomalies,
            route=latest_route,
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
                    "period_start": period_start.isoformat(),
                    "period_end": period_end.isoformat(),
                    "route": latest_route,
                    "metrics": aggregate_metrics,
                    "anomalies": anomalies,
                    "insights": insights,
                },
            )
        except Exception:
            import logging
            logging.getLogger(__name__).exception("Could not index movement analysis in Elasticsearch")

        return {
            "analysis_id": str(analysis.id),
            "delivery_man_id": delivery_man_id,
            "created_at": analysis.created_at.isoformat(),
            "period_start": period_start.isoformat(),
            "period_end": period_end.isoformat(),
            "metrics": aggregate_metrics,
            "anomalies": anomalies,
            "insights": insights,
            "route": latest_route,
        }

    async def get_session_route(self, db: AsyncSession, delivery_man_id: int, session_id: UUID) -> dict:
        movement = await db.get(MovementSession, session_id)
        if movement is None or movement.delivery_man_id != delivery_man_id:
            raise ValueError("Movement session was not found.")
        result = await db.execute(
            select(MovementPoint).where(MovementPoint.session_id == session_id)
            .order_by(MovementPoint.captured_at.asc())
        )
        points = [{
            "captured_at": item.captured_at,
            "latitude": item.latitude,
            "longitude": item.longitude,
            "accuracy_m": item.accuracy_m,
            "speed_mps": item.speed_mps,
        } for item in result.scalars().all()]
        metrics, route = calculate_route(points)
        return {"session_id": str(session_id), "delivery_id": movement.delivery_id, "metrics": metrics, "geojson": route}
