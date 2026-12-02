from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING

class MongoSuggestionRepository:
    def __init__(self, database: AsyncIOMotorDatabase, suggestions_name: str, outbox_name: str):
        self._suggestions = database[suggestions_name]
        self._outbox = database[outbox_name]

    async def ensure_indexes(self) -> None:
        await self._suggestions.create_index([("clientId", ASCENDING), ("generatedAt", DESCENDING)])
        await self._suggestions.create_index("requestId", unique=True)
        await self._outbox.create_index([("status", ASCENDING), ("createdAt", ASCENDING)])
        await self._outbox.create_index("messageId", unique=True)

    async def save_with_outbox(self, request_id: str, response: dict) -> None:
        now = datetime.now(timezone.utc)
        document = {**response, "requestId": request_id, "generatedAt": now}
        await self._suggestions.update_one(
            {"requestId": request_id}, {"$setOnInsert": document}, upsert=True
        )
        await self._outbox.update_one(
            {"messageId": request_id},
            {"$setOnInsert": {"messageId": request_id, "topic": "event.recommendation.responses",
                              "key": str(response["clientId"]), "payload": response,
                              "status": "PENDING", "createdAt": now, "attempts": 0}},
            upsert=True
        )

    async def pending_outbox(self, limit: int = 50) -> list[dict]:
        cursor = self._outbox.find({"status": "PENDING"}).sort("createdAt", ASCENDING).limit(limit)
        return [item async for item in cursor]

    async def mark_published(self, message_id: str) -> None:
        await self._outbox.update_one(
            {"messageId": message_id},
            {"$set": {"status": "PUBLISHED", "publishedAt": datetime.now(timezone.utc)}}
        )

    async def mark_attempt(self, message_id: str, error: str) -> None:
        await self._outbox.update_one(
            {"messageId": message_id},
            {"$inc": {"attempts": 1}, "$set": {"lastError": error[:1000]}}
        )

    async def latest_for_client(self, client_id: int, limit: int) -> list[dict]:
        pipeline = [
            {"$match": {"clientId": client_id}},
            {"$unwind": "$suggestions"},
            {"$sort": {"generatedAt": -1, "suggestions.score": -1}},
            {"$limit": limit},
            {"$project": {"_id": 0, "clientId": 1, "generatedAt": 1,
                          "modelVersion": 1, "suggestion": "$suggestions"}}
        ]
        return [item async for item in self._suggestions.aggregate(pipeline)]
