from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class StartSessionRequest(BaseModel):
    delivery_id: int = Field(gt=0)


class LocationPointRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy_m: float = Field(gt=0, le=1000)
    captured_at: datetime
    speed_mps: float | None = Field(default=None, ge=0, le=100)
    heading_deg: float | None = Field(default=None, ge=0, lt=360)


class MovementSessionResponse(BaseModel):
    id: UUID
    delivery_id: int
    started_at: datetime
    ended_at: datetime | None
    status: str
    model_config = ConfigDict(from_attributes=True)


class AssignmentSummary(BaseModel):
    delivery_id: int
    order_id: int
    delivery_status: str
    order_status: str
    delivery_date: datetime
    order_time: str
    order_total: float
    movement_sessions: int = 0


class MovementOverview(BaseModel):
    delivery_man_id: int
    assignment_count: int
    active_assignments: int
    completed_assignments: int
    recorded_sessions: int
    total_distance_km: float
    average_speed_kmh: float
    total_active_minutes: float
    total_stops: int
    assignments: list[AssignmentSummary]
    recent_sessions: list[dict]
    latest_route: dict | None = None


class AnalysisResponse(BaseModel):
    analysis_id: UUID
    delivery_man_id: int
    created_at: datetime
    period_start: datetime
    period_end: datetime
    metrics: dict
    anomalies: list[dict]
    insights: list[dict]
    route: dict | None = None
