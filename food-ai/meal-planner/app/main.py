from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException

from app.schemas import MealPlanRequest, MealPlanResponse
from app.workflow import meal_plan_workflow

app = FastAPI(title="Agentic Meal Planner API", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/v1/meal-plans/preview", response_model=MealPlanResponse)
def preview_meal_plan(request: MealPlanRequest) -> MealPlanResponse:
    try:
        result = meal_plan_workflow.invoke({"request": request, "notes": []})
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Meal plan could not be generated from current data") from exc

    meals = result.get("meals", [])
    return MealPlanResponse(
        status="preview",
        budget_limit=result["budget_limit"],
        estimated_total=result["estimated_total"],
        remaining_budget=result["remaining_budget"],
        meals=meals,
        notes=result.get("notes", []),
    )
