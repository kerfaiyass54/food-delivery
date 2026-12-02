from datetime import date, time
from decimal import Decimal

from pydantic import BaseModel, Field


class MealPlanRequest(BaseModel):
    start_date: date
    days: int = Field(default=3, ge=1, le=7)
    budget_limit: Decimal = Field(gt=0)
    preferred_terms: list[str] = Field(default_factory=list, max_length=12)
    requested_time: time | None = None


class PlannedMeal(BaseModel):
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
    meals: list[PlannedMeal]
    notes: list[str]
