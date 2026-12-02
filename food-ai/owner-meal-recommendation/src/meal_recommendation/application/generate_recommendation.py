import asyncio
from datetime import datetime, timezone
from ..domain.entities import MealRecommendation
from ..domain.repositories import RecommendationRepository
from .agents.existing_meals_agent import ExistingMealsAgent
from .agents.quantity_budget_agent import QuantityBudgetAgent
from .agents.schedule_agent import ScheduleAgent
from .commands import GenerateRecommendationCommand

class GenerateRecommendation:
    def __init__(self, meals_agent: ExistingMealsAgent, budget_agent: QuantityBudgetAgent,
                 schedule_agent: ScheduleAgent, repository: RecommendationRepository) -> None:
        self._meals_agent = meals_agent
        self._budget_agent = budget_agent
        self._schedule_agent = schedule_agent
        self._repository = repository

    async def execute(self, command: GenerateRecommendationCommand) -> MealRecommendation:
        context = {
            "ownerId": command.owner_id, "clientId": command.client_id,
            "requestedDate": command.requested_date.isoformat(),
            "startTime": command.start_time.isoformat(),
            "durationMinutes": command.duration_minutes,
            "peopleCount": command.people_count, "preferences": command.preferences,
        }
        meals, budget = await asyncio.gather(
            self._meals_agent.execute(command.command_id, context),
            self._budget_agent.execute(command.command_id, context),
        )
        schedule = await self._schedule_agent.execute(
            command.requested_date, command.start_time, command.duration_minutes,
            meals.get("restaurantSchedule", {}),
        )
        if not schedule["valid"]:
            raise ValueError(schedule["reason"])

        recommendation = {
            "summary": "Review this proposal before creating a command.",
            "candidateMeals": meals.get("meals", []),
            "quantityPlan": budget.get("quantityPlan", []),
            "budget": budget.get("budget"),
            "estimatedTotal": budget.get("estimatedTotal"),
            "remainingBudget": budget.get("remainingBudget"),
            "currency": budget.get("currency", "EUR"),
        }
        aggregate = MealRecommendation(
            owner_id=command.owner_id, client_id=command.client_id,
            command_id=command.command_id, created_at=datetime.now(timezone.utc),
            schedule=schedule, existing_meals=meals, quantity_budget=budget,
            recommendation=recommendation,
        )
        return await self._repository.save(aggregate)
