from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import analytics, health, tracking
from app.core.security import KeycloakAuthMiddleware
from app.core.config import settings
from app.core.database import engine
from app.core.elasticsearch import close_elasticsearch, connect_elasticsearch


@asynccontextmanager
async def lifespan(_: FastAPI):
    await connect_elasticsearch()
    yield
    await close_elasticsearch()
    await engine.dispose()


app = FastAPI(
    title=settings.app_name,
    description="Privacy-scoped GPS tracking and AI-assisted geospatial analytics for delivery operations.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)
app.add_middleware(KeycloakAuthMiddleware)
app.include_router(health.router, prefix=settings.api_prefix)
app.include_router(tracking.router, prefix=settings.api_prefix)
app.include_router(analytics.router, prefix=settings.api_prefix)
