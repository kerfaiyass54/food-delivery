from dataclasses import dataclass
from datetime import datetime
from typing import Any

@dataclass(frozen=True)
class RecommendationRequest:
    message_id: str
    correlation_id: str
    client_id: int
    budget: float
    city: str

@dataclass(frozen=True)
class EventCandidate:
    event_id: int
    event_name: str
    event_date: str
    event_hour: str
    theme: str
    description: str
    ticket_price: float
    restaurant_id: int
    restaurant_name: str
    restaurant_address: str
    popularity: int

@dataclass(frozen=True)
class EventSuggestion:
    event_id: int
    event_name: str
    event_date: str
    event_hour: str
    theme: str
    restaurant_id: int
    restaurant_name: str
    restaurant_address: str
    ticket_price: float
    score: float
    reason: str

def utc_now() -> datetime:
    return datetime.utcnow()
