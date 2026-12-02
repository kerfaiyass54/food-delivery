from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .security import KeycloakAuthMiddleware

from .api.health import router as health_router
from .api.routes import router as command_descriptions_router
from .application.command_description_service import CommandDescriptionService
from .core.config import get_settings
from .infrastructure.mongo_client import MongoDatabase
from .infrastructure.mongo_command_description_repository import MongoCommandDescriptionRepository


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    mongo = MongoDatabase(settings.mongodb_url, settings.mongodb_database)
    try:
        await mongo.check_connection()
        repository = MongoCommandDescriptionRepository(mongo.database[settings.mongodb_collection])
        await repository.ensure_indexes()

        app.state.settings = settings
        app.state.mongo_database = mongo
        app.state.command_description_service = CommandDescriptionService(
            repository, settings.max_description_length
        )
        yield
    finally:
        await mongo.close()


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title="Food Delivery Command Description Service",
        version="2.0.0",
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )
    application.add_middleware(KeycloakAuthMiddleware)
    application.include_router(health_router)
    application.include_router(command_descriptions_router)
    return application


app = create_app()
