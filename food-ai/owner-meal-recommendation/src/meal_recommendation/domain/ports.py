from typing import Any, Protocol

class AgentRequestPort(Protocol):
    async def request(self, command_id: int | None, payload: dict[str, Any]) -> dict[str, Any]: ...
