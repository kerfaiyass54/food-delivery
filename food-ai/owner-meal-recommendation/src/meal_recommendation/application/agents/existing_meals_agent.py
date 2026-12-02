from typing import Any
from ...domain.ports import AgentRequestPort

class ExistingMealsAgent:
    """Retrieves the menu and ranks candidates using owner-supplied keyword hints."""
    def __init__(self, gateway: AgentRequestPort) -> None:
        self._gateway = gateway

    async def execute(self, command_id: int | None, context: dict[str, Any]) -> dict[str, Any]:
        result = await self._gateway.request(command_id, context)
        preferences = [value.casefold() for value in context.get("preferences", []) if value.strip()]
        meals = result.get("meals", [])
        ranked = []
        for meal in meals:
            searchable = f"{meal.get('name', '')} {meal.get('type', '')}".casefold()
            matches = [value for value in preferences if value in searchable]
            ranked.append({**meal, "preferenceMatches": matches})
        ranked.sort(key=lambda meal: (-len(meal["preferenceMatches"]), str(meal.get("name", "")).casefold()))
        return {**result, "meals": ranked}
