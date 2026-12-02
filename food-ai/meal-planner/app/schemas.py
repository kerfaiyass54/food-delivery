from datetime import date, time
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator


class MealPlanRequest(BaseModel):
    start_date: date
    days: int = Field(default=3, ge=1, le=7)
    budget_limit: Decimal | None = Field(default=None, gt=0)
    client_id: int | None = Field(default=None, gt=0)
    preferred_terms: list[str] = Field(default_factory=list, max_length=12)
    requested_time: time | None = None

    @model_validator(mode="after")
    def validate_budget_source(self):
        if self.budget_limit is None and self.client_id is None:
            raise ValueError("Provide budget_limit or client_id so the budget agent can apply a limit.")
        return self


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
