from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.health import router as health_router
from .security import KeycloakAuthMiddleware
from .api.routes import router as recommendation_router
from .application.agents.existing_meals_agent import ExistingMealsAgent
from .application.agents.quantity_budget_agent import QuantityBudgetAgent
from .application.agents.schedule_agent import ScheduleAgent
from .application.generate_recommendation import GenerateRecommendation
from .core.config import get_settings
from .infrastructure.kafka.kafka_rpc_client import KafkaRpcClient
from .infrastructure.mongo_client import MongoDatabase
from .infrastructure.mongo_recommendation_repository import MongoRecommendationRepository

@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    mongo = MongoDatabase(settings.mongodb_url, settings.mongodb_database)
    menu_rpc = KafkaRpcClient(
        settings.kafka_bootstrap_servers, settings.kafka_client_id, settings.kafka_group_id,
        settings.kafka_menu_request_topic, settings.kafka_menu_response_topic,
        settings.kafka_request_timeout_seconds,
    )
    budget_rpc = KafkaRpcClient(
        settings.kafka_bootstrap_servers, settings.kafka_client_id, settings.kafka_group_id,
        settings.kafka_budget_request_topic, settings.kafka_budget_response_topic,
        settings.kafka_request_timeout_seconds,
    )
    started_menu = False
    started_budget = False
    try:
        await mongo.check_connection()
        repository = MongoRecommendationRepository(mongo.database[settings.mongodb_collection])
        await repository.ensure_indexes()
        await menu_rpc.start()
        started_menu = True
        await budget_rpc.start()
        started_budget = True

        app.state.settings = settings
        app.state.mongo_database = mongo
        app.state.recommendation_repository = repository
        app.state.generate_recommendation = GenerateRecommendation(
            ExistingMealsAgent(menu_rpc), QuantityBudgetAgent(budget_rpc),
            ScheduleAgent(), repository,
        )
        yield
    finally:
        if started_budget:
            await budget_rpc.close()
        if started_menu:
            await menu_rpc.close()
        await mongo.close()

def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(title="Owner Agentic Meal Recommendation", version="2.0.0", lifespan=lifespan)
    application.add_middleware(
        CORSMiddleware, allow_origins=settings.allowed_origins, allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["Content-Type", "Authorization"],
    )
    application.add_middleware(KeycloakAuthMiddleware)
    application.include_router(health_router)
    application.include_router(recommendation_router)
    return application

app = create_app()
