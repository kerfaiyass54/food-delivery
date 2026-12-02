from contextlib import asynccontextmanager

from bson import ObjectId
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import DESCENDING

from .agents import ExistingMealsAgent, QuantityBudgetAgent, ScheduleAgent
from .config import settings
from .kafka_rpc import KafkaRpcClient
from .orchestrator import MealRecommendationOrchestrator
from .schemas import RecommendationRequest


@asynccontextmanager
async def lifespan(app: FastAPI):
    mongo = AsyncIOMotorClient(settings.mongodb_url, serverSelectionTimeoutMS=5000)
    collection = mongo[settings.mongodb_database][settings.mongodb_collection]
    await collection.create_index([("owner_id", 1), ("created_at", DESCENDING)])
    common = {
        "bootstrap_servers": settings.kafka_bootstrap_servers,
        "client_id": settings.kafka_client_id,
        "group_id": settings.kafka_group_id,
        "timeout_seconds": settings.kafka_request_timeout_seconds,
    }
    menu_rpc = KafkaRpcClient(
        **common, request_topic=settings.kafka_menu_request_topic,
        response_topic=settings.kafka_menu_response_topic,
    )
    budget_rpc = KafkaRpcClient(
        **common, request_topic=settings.kafka_budget_request_topic,
        response_topic=settings.kafka_budget_response_topic,
    )
    await menu_rpc.start()
    await budget_rpc.start()
    app.state.mongo = mongo
    app.state.orchestrator = MealRecommendationOrchestrator(
        ScheduleAgent(), ExistingMealsAgent(menu_rpc), QuantityBudgetAgent(budget_rpc), collection
    )
    try:
        yield
    finally:
        await menu_rpc.close()
        await budget_rpc.close()
        mongo.close()


app = FastAPI(title="Owner Agentic Meal Recommendation", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=settings.allowed_origins, allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["Content-Type"],
)


@app.get("/health")
async def health(request: Request):
    await request.app.state.mongo.admin.command("ping")
    return {"status": "healthy", "service": settings.service_name}


@app.post("/api/v1/recommendations", status_code=201)
async def create_recommendation(payload: RecommendationRequest, request: Request):
    try:
        return await request.app.state.orchestrator.recommend(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except TimeoutError as exc:
        raise HTTPException(status_code=504, detail="A downstream Kafka agent timed out.") from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Recommendation agents failed: {exc}") from exc


@app.get("/api/v1/recommendations/{recommendation_id}")
async def get_recommendation(recommendation_id: str, request: Request):
    if not ObjectId.is_valid(recommendation_id):
        raise HTTPException(status_code=404, detail="Recommendation not found.")
    document = await request.app.state.mongo[settings.mongodb_database][settings.mongodb_collection].find_one(
        {"_id": ObjectId(recommendation_id)}
    )
    if not document:
        raise HTTPException(status_code=404, detail="Recommendation not found.")
    document["id"] = str(document.pop("_id"))
    return document


@app.get("/api/v1/owners/{owner_id}/recommendations")
async def list_recommendations(owner_id: int, request: Request, limit: int = 50):
    if owner_id <= 0:
        raise HTTPException(status_code=422, detail="owner_id must be positive.")
    collection = request.app.state.mongo[settings.mongodb_database][settings.mongodb_collection]
    cursor = collection.find({"owner_id": owner_id}).sort("created_at", DESCENDING).limit(min(max(limit, 1), 100))
    results = []
    async for document in cursor:
        document["id"] = str(document.pop("_id"))
        results.append(document)
    return results
