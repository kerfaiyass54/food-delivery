from typing import Any
from motor.motor_asyncio import AsyncIOMotorCollection
from pymongo import DESCENDING, ReturnDocument
from ..domain.entities import CommandDescription

class MongoCommandDescriptionRepository:
    def __init__(self, collection: AsyncIOMotorCollection) -> None:
        self._collection = collection

    async def ensure_indexes(self) -> None:
        await self._collection.create_index("command_id", unique=True, name="uq_command_description")
        await self._collection.create_index([("owner_id", 1), ("created_at", DESCENDING)], name="ix_owner_created")
        await self._collection.create_index([("client_id", 1), ("created_at", DESCENDING)], name="ix_client_created")

    async def save(self, item: CommandDescription) -> CommandDescription:
        document = await self._collection.find_one_and_update(
            {"command_id": item.command_id},
            {"$set": {"client_id": item.client_id, "owner_id": item.owner_id,
                      "description": item.description, "updated_at": item.updated_at},
             "$setOnInsert": {"created_at": item.created_at}},
            upsert=True, return_document=ReturnDocument.AFTER,
        )
        return self._to_entity(document)

    async def find_for_owner(self, owner_id: int, limit: int) -> list[CommandDescription]:
        return await self._find({"owner_id": owner_id}, limit)

    async def find_for_client(self, client_id: int, limit: int) -> list[CommandDescription]:
        return await self._find({"client_id": client_id}, limit)

    async def _find(self, query: dict[str, Any], limit: int) -> list[CommandDescription]:
        cursor = self._collection.find(query).sort("created_at", DESCENDING).limit(limit)
        return [self._to_entity(document) async for document in cursor]

    @staticmethod
    def _to_entity(document: dict[str, Any]) -> CommandDescription:
        return CommandDescription(
            id=str(document["_id"]), command_id=document["command_id"],
            client_id=document["client_id"], owner_id=document["owner_id"],
            description=document["description"], created_at=document["created_at"],
            updated_at=document["updated_at"],
        )
