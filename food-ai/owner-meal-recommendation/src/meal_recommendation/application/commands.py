from dataclasses import dataclass
from datetime import date, time

@dataclass(frozen=True, slots=True)
class GenerateRecommendationCommand:
    owner_id: int
    client_id: int
    requested_date: date
    start_time: time
    duration_minutes: int
    people_count: int
    preferences: list[str]
    command_id: int | None = None
