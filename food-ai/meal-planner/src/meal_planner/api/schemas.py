from datetime import date, time
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator


class MealPlanRequest(BaseModel):
    start_date: date
    days: int = Field(default=3, ge=1, le=7)
    budget_limit: Decimal = Field(gt=0, le=Decimal("10000"))
    preferred_terms: list[str] = Field(default_factory=list, max_length=12)
    requested_time: time | None = None

    @field_validator("preferred_terms")
    @classmethod
    def clean_terms(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip()[:60] for value in values if value.strip()]
        return list(dict.fromkeys(cleaned))


class PlannedMealResponse(BaseModel):
    date: date
    product_id: int
    product_name: str
    product_type: str
    price: Decimal
    restaurant_id: int
    restaurant_name: str
    chef_id: int
    chef_name: str
    reason: str


class MealPlanResponse(BaseModel):
    status: str
    budget_limit: Decimal
    estimated_total: Decimal
    remaining_budget: Decimal
    meals: list[PlannedMealResponse]
    notes: list[str]
