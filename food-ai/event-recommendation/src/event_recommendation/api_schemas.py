from pydantic import BaseModel, Field

class EventRecommendationRequestPayload(BaseModel):
    clientId: int = Field(gt=0)
    budget: float = Field(gt=0)
    city: str = Field(min_length=2, max_length=120)

class EventSuggestionPayload(BaseModel):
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

class LatestSuggestionsResponse(BaseModel):
    clientId: int
    suggestions: list[EventSuggestionPayload]
