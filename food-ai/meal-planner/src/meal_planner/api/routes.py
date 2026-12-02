from datetime import datetime, timedelta, timezone
from decimal import Decimal
from functools import lru_cache

from fastapi import APIRouter, HTTPException

from meal_planner.api.schemas import MealPlanRequest, MealPlanResponse, PlannedMealResponse
from meal_planner.application.workflow import build_workflow
from meal_planner.config import get_settings
from meal_planner.domain.models import MealPlanCriteria
from meal_planner.infrastructure.menu_cache import CachedMenuProvider
from meal_planner.infrastructure.postgres.repository import PostgresMenuRepository

router = APIRouter()


@lru_cache
def _meal_plan_workflow():
    settings = get_settings()
    provider = CachedMenuProvider(
        PostgresMenuRepository(),
        ttl_seconds=settings.menu_cache_ttl_seconds,
    )
    return build_workflow(provider)


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.post("/api/v1/meal-plans/preview", response_model=MealPlanResponse)
def preview_meal_plan(request: MealPlanRequest) -> MealPlanResponse:
    today = datetime.now(timezone.utc).date()
    if request.start_date < today:
        raise HTTPException(status_code=422, detail="start_date must be today or a future date")
    if request.start_date > today + timedelta(days=90):
        raise HTTPException(status_code=422, detail="start_date must be within the next 90 days")

    criteria = MealPlanCriteria(
        start_date=request.start_date,
        days=request.days,
        budget_limit=Decimal(request.budget_limit),
        preferred_terms=tuple(request.preferred_terms),
        requested_time=request.requested_time,
    )
    try:
        result = _meal_plan_workflow().invoke({"request": criteria, "notes": []})
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Meal plan preview could not be generated from the current menu catalogue",
        ) from exc

    meals = [
        PlannedMealResponse(
            date=meal.date,
            product_id=meal.item.product_id,
            product_name=meal.item.product_name,
            product_type=meal.item.product_type,
            price=meal.item.price,
            restaurant_id=meal.item.restaurant_id,
            restaurant_name=meal.item.restaurant_name,
            chef_id=meal.item.chef_id,
            chef_name=meal.item.chef_name,
            reason=meal.reason,
        )
        for meal in result.get("meals", [])
    ]
    return MealPlanResponse(
        status="preview",
        budget_limit=criteria.budget_limit,
        estimated_total=result["estimated_total"],
        remaining_budget=result["remaining_budget"],
        meals=meals,
        notes=result.get("notes", []),
    )
