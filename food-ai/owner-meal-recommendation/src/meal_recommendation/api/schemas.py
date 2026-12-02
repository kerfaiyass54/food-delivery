from datetime import date, datetime, time
from pydantic import BaseModel, ConfigDict, Field

class RecommendationRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    owner_id: int = Field(alias="ownerId", gt=0)
    client_id: int = Field(alias="clientId", gt=0)
    command_id: int | None = Field(default=None, alias="commandId", gt=0)
    requested_date: date = Field(alias="requestedDate")
    start_time: time = Field(alias="startTime")
    duration_minutes: int = Field(alias="durationMinutes", ge=15, le=1440)
    people_count: int = Field(alias="peopleCount", ge=1, le=500)
    preferences: list[str] = Field(default_factory=list, max_length=30)

class RecommendationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str | None = None
    owner_id: int
    client_id: int
    command_id: int | None
    created_at: datetime
    schedule: dict
    existing_meals: dict
    quantity_budget: dict
    recommendation: dict
