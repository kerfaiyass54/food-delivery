from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorCollection
from pymongo import DESCENDING
from ..domain.entities import MealRecommendation

class MongoRecommendationRepository:
    def __init__(self, collection: AsyncIOMotorCollection) -> None:
        self._collection = collection

    async def ensure_indexes(self) -> None:
        await self._collection.create_index([("owner_id", 1), ("created_at", DESCENDING)], name="ix_owner_created")
        await self._collection.create_index([("client_id", 1), ("created_at", DESCENDING)], name="ix_client_created")

    async def save(self, item: MealRecommendation) -> MealRecommendation:
        document = {
            "owner_id": item.owner_id, "client_id": item.client_id, "command_id": item.command_id,
            "created_at": item.created_at, "schedule": item.schedule,
            "existing_meals": item.existing_meals, "quantity_budget": item.quantity_budget,
            "recommendation": item.recommendation,
        }
        result = await self._collection.insert_one(document)
        return MealRecommendation(**{**document, "id": str(result.inserted_id)})

    async def get_by_id(self, recommendation_id: str) -> MealRecommendation | None:
        if not ObjectId.is_valid(recommendation_id):
            return None
        document = await self._collection.find_one({"_id": ObjectId(recommendation_id)})
        return self._to_entity(document) if document else None

    async def list_for_owner(self, owner_id: int, limit: int) -> list[MealRecommendation]:
        cursor = self._collection.find({"owner_id": owner_id}).sort("created_at", DESCENDING).limit(limit)
        return [self._to_entity(item) async for item in cursor]

    @staticmethod
    def _to_entity(document: dict) -> MealRecommendation:
        return MealRecommendation(
            id=str(document["_id"]), owner_id=document["owner_id"], client_id=document["client_id"],
            command_id=document.get("command_id"), created_at=document["created_at"],
            schedule=document["schedule"], existing_meals=document["existing_meals"],
            quantity_budget=document["quantity_budget"], recommendation=document["recommendation"],
        )
