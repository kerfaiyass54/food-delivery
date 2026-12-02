import asyncio
from datetime import datetime, timezone
from typing import Any

from .agents import ExistingMealsAgent, QuantityBudgetAgent, ScheduleAgent


class MealRecommendationOrchestrator:
    def __init__(
        self,
        schedule_agent: ScheduleAgent,
        meals_agent: ExistingMealsAgent,
        budget_agent: QuantityBudgetAgent,
        collection,
    ):
        self.schedule_agent = schedule_agent
        self.meals_agent = meals_agent
        self.budget_agent = budget_agent
        self.collection = collection

    async def recommend(self, request) -> dict[str, Any]:
        schedule = await self.schedule_agent.run(
            request.requested_date,
            request.start_time,
            request.duration_minutes,
            request.schedule_start,
            request.schedule_end,
        )
        if not schedule["valid"]:
            raise ValueError(schedule["reason"])

        shared_context = {
            "ownerId": request.owner_id,
            "clientId": request.client_id,
            "requestedDate": request.requested_date.isoformat(),
            "startTime": request.start_time.isoformat(),
            "scheduleStart": request.schedule_start.isoformat(),
            "scheduleEnd": request.schedule_end.isoformat(),
            "durationMinutes": request.duration_minutes,
            "peopleCount": request.people_count,
            "preferences": request.preferences,
        }
        meals, quantity = await asyncio.gather(
            self.meals_agent.run(request.command_id, shared_context),
            self.budget_agent.run(request.command_id, shared_context),
        )
        recommendation = {
            "summary": "Review the candidate meals and quantities before creating a command.",
            "candidateMeals": meals.get("meals", meals),
            "quantityPlan": quantity.get("quantityPlan", quantity),
            "budget": quantity.get("budget"),
            "currency": quantity.get("currency", "EUR"),
        }
        document = {
            "owner_id": request.owner_id,
            "client_id": request.client_id,
            "command_id": request.command_id,
            "created_at": datetime.now(timezone.utc),
            "schedule": schedule,
            "existing_meals": meals,
            "quantity_budget": quantity,
            "recommendation": recommendation,
        }
        result = await self.collection.insert_one(document)
        document["id"] = str(result.inserted_id)
        document.pop("_id", None)
        return document
