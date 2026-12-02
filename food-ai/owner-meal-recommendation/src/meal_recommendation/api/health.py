from fastapi import APIRouter, Request

router = APIRouter(tags=["health"])

@router.get("/health")
async def health(request: Request) -> dict[str, str]:
    await request.app.state.mongo_database.check_connection()
    return {"status": "healthy", "service": request.app.state.settings.service_name}
