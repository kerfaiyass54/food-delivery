import pytest
from command_descriptions.application.command_description_service import CommandDescriptionService

class InMemoryRepository:
    def __init__(self):
        self.items = {}
    async def ensure_indexes(self): pass
    async def save(self, item):
        self.items[item.command_id] = item
        return item
    async def find_for_owner(self, owner_id, limit):
        return [item for item in self.items.values() if item.owner_id == owner_id][:limit]
    async def find_for_client(self, client_id, limit):
        return [item for item in self.items.values() if item.client_id == client_id][:limit]

@pytest.mark.asyncio
async def test_submit_normalizes_and_persists_description():
    repository = InMemoryRepository()
    result = await CommandDescriptionService(repository, 100).submit(10, 4, 2, "  Please   deliver   after  6 PM  ")
    assert result.description == "Please deliver after 6 PM"
    assert repository.items[10].client_id == 4

@pytest.mark.asyncio
async def test_submit_rejects_blank_description():
    with pytest.raises(ValueError, match="blank"):
        await CommandDescriptionService(InMemoryRepository(), 100).submit(10, 4, 2, "  \n ")

@pytest.mark.asyncio
async def test_submit_enforces_configured_limit():
    with pytest.raises(ValueError, match="5 characters"):
        await CommandDescriptionService(InMemoryRepository(), 5).submit(10, 4, 2, "too long")
