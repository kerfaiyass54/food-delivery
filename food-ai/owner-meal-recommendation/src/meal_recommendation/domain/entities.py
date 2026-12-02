from dataclasses import dataclass
from datetime import datetime
from typing import Any

@dataclass(frozen=True, slots=True)
class MealRecommendation:
    owner_id: int
    client_id: int
    command_id: int | None
    created_at: datetime
    schedule: dict[str, Any]
    existing_meals: dict[str, Any]
    quantity_budget: dict[str, Any]
    recommendation: dict[str, Any]
    id: str | None = None
