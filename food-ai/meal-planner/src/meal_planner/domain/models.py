from dataclasses import dataclass
from datetime import date, time
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class MealPlanCriteria:
    start_date: date
    days: int
    budget_limit: Decimal
    preferred_terms: tuple[str, ...] = ()
    requested_time: time | None = None


@dataclass(frozen=True, slots=True)
class MenuItem:
    product_id: int
    product_name: str
    product_type: str
    price: Decimal
    stock: int
    chef_id: int
    chef_name: str
    chef_speciality: str
    restaurant_id: int
    restaurant_name: str
    restaurant_status: int
    time_open: time | None
    time_close: time | None
    operating_days: tuple[str, ...]
    off_days: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class PlannedMeal:
    date: date
    item: MenuItem
    reason: str
