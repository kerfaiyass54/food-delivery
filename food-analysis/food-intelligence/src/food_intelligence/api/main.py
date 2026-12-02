from fastapi import FastAPI

from food_intelligence.api.routes import router
from food_intelligence.security import KeycloakAuthMiddleware

app = FastAPI(
    title="Food Intelligence API",
    version="2.0.0",
    description="Layered PostgreSQL-to-Elasticsearch food product analytics.",
)
app.add_middleware(KeycloakAuthMiddleware)
app.include_router(router)
