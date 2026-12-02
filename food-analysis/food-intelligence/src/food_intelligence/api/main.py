from fastapi import FastAPI

from food_intelligence.api.routes import router

app = FastAPI(
    title="Food Intelligence API",
    version="2.0.0",
    description="Layered PostgreSQL-to-Elasticsearch food product analytics.",
)
app.include_router(router)
