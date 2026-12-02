from datetime import datetime, timezone
from ..domain.entities import CommandDescription
from ..domain.repositories import CommandDescriptionRepository

class CommandDescriptionService:
    def __init__(self, repository: CommandDescriptionRepository, max_length: int) -> None:
        self._repository = repository
        self._max_length = max_length

    async def submit(self, command_id: int, client_id: int, owner_id: int, description: str) -> CommandDescription:
        normalized = " ".join(description.split())
        if not normalized:
            raise ValueError("Description must not be blank.")
        if len(normalized) > self._max_length:
            raise ValueError(f"Description must not exceed {self._max_length} characters.")
        now = datetime.now(timezone.utc)
        return await self._repository.save(CommandDescription(
            command_id=command_id, client_id=client_id, owner_id=owner_id,
            description=normalized, created_at=now, updated_at=now,
        ))

    async def list_for_owner(self, owner_id: int, limit: int = 50) -> list[CommandDescription]:
        return await self._repository.find_for_owner(owner_id, min(max(limit, 1), 100))

    async def list_for_client(self, client_id: int, limit: int = 50) -> list[CommandDescription]:
        return await self._repository.find_for_client(client_id, min(max(limit, 1), 100))
