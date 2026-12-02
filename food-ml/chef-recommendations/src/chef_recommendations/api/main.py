from fastapi import FastAPI

from chef_recommendations.api.routes import router

app = FastAPI(
    title="Chef Recommendation Service",
    version="2.0.0",
    description="Local catalogue ranking plus separately sourced Food.com recipe inspiration.",
)
app.include_router(router)
