from fastapi import APIRouter, HTTPException, Request

router = APIRouter()

@router.get("/health")
async def health(request: Request):
    return {"status": "healthy", "service": "event-recommendation"}

@router.get("/api/v1/clients/{client_id}/suggestions")
async def latest_suggestions(client_id: int, request: Request, limit: int = 5):
    if client_id <= 0 or limit < 1 or limit > 5:
        raise HTTPException(status_code=400, detail="client_id must be positive and limit must be between 1 and 5.")
    repository = request.app.state.suggestion_repository
    documents = await repository.latest_for_client(client_id, limit)
    suggestions = []
    for document in documents:
        item = document["suggestion"]
        item["generatedAt"] = document["generatedAt"].isoformat()
        item["modelVersion"] = document.get("modelVersion")
        suggestions.append(item)
    return {"clientId": client_id, "suggestions": suggestions}
