from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorCollection
from pymongo import DESCENDING, ReturnDocument


class CommandDescriptionRepository:
    def __init__(self, collection: AsyncIOMotorCollection):
        self.collection = collection

    async def ensure_indexes(self) -> None:
        await self.collection.create_index([("command_id", 1)], unique=True)
        await self.collection.create_index([("owner_id", 1), ("created_at", DESCENDING)])
        await self.collection.create_index([("client_id", 1), ("created_at", DESCENDING)])

    @staticmethod
    def _serialize(document: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": str(document["_id"]),
            "command_id": document["command_id"],
            "client_id": document["client_id"],
            "owner_id": document["owner_id"],
            "description": document["description"],
            "created_at": document["created_at"],
            "updated_at": document["updated_at"],
        }

    async def upsert(self, command_id: int, client_id: int, owner_id: int, description: str) -> dict:
        now = datetime.now(timezone.utc)
        document = await self.collection.find_one_and_update(
            {"command_id": command_id},
            {
                "$set": {
                    "client_id": client_id,
                    "owner_id": owner_id,
                    "description": description,
                    "updated_at": now,
                },
                "$setOnInsert": {"created_at": now},
            },
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        return self._serialize(document)

    async def list_for_owner(self, owner_id: int, limit: int = 100) -> list[dict]:
        cursor = self.collection.find({"owner_id": owner_id}).sort("created_at", DESCENDING).limit(limit)
        return [self._serialize(item) async for item in cursor]

    async def list_for_client(self, client_id: int, limit: int = 100) -> list[dict]:
        cursor = self.collection.find({"client_id": client_id}).sort("created_at", DESCENDING).limit(limit)
        return [self._serialize(item) async for item in cursor]
