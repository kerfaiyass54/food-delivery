from typing import Any
from ...domain.ports import AgentRequestPort

class ExistingMealsAgent:
    """Fetches the owner's available catalogue and restaurant schedule through the C# boundary."""
    def __init__(self, gateway: AgentRequestPort) -> None:
        self._gateway = gateway

    async def execute(self, command_id: int | None, context: dict[str, Any]) -> dict[str, Any]:
        return await self._gateway.request(command_id, context)
