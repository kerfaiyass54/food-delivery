from fastapi import FastAPI

from meal_planner.api.routes import router

app = FastAPI(
    title="Agentic Meal Planner",
    version="2.0.0",
    description="A layered, deterministic LangGraph workflow for menu-aware meal plan previews.",
)
app.include_router(router)
