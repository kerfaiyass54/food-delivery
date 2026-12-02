from typing import Any
from ...domain.ports import AgentRequestPort

class QuantityBudgetAgent:
    """Fetches the client's budget and stock-aware quantity plan through the C# boundary."""
    def __init__(self, gateway: AgentRequestPort) -> None:
        self._gateway = gateway

    async def execute(self, command_id: int | None, context: dict[str, Any]) -> dict[str, Any]:
        return await self._gateway.request(command_id, context)
