from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from ..security import require_resource_owner, require_role
from ..application.commands import GenerateRecommendationCommand
from ..application.generate_recommendation import GenerateRecommendation
from ..domain.repositories import RecommendationRepository
from .dependencies import get_generate_recommendation, get_recommendation_repository
from .schemas import RecommendationRequest, RecommendationResponse

router = APIRouter(prefix="/api/v1", tags=["recommendations"])

@router.post("/recommendations", response_model=RecommendationResponse, status_code=status.HTTP_201_CREATED)
async def create_recommendation(payload: RecommendationRequest, request: Request,
                                use_case: GenerateRecommendation = Depends(get_generate_recommendation)):
    require_role(request, "owner")
    require_resource_owner(request, "owner_id", payload.owner_id)
    command = GenerateRecommendationCommand(
        owner_id=payload.owner_id, client_id=payload.client_id, command_id=payload.command_id,
        requested_date=payload.requested_date, start_time=payload.start_time,
        duration_minutes=payload.duration_minutes, people_count=payload.people_count,
        preferences=payload.preferences,
    )
    try:
        return await use_case.execute(command)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except TimeoutError as exc:
        raise HTTPException(status_code=504, detail="A downstream agent timed out. Retry the request.") from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail="A downstream agent could not complete its request.") from exc

@router.get("/recommendations/{recommendation_id}", response_model=RecommendationResponse)
async def get_recommendation(recommendation_id: str, request: Request,
                             repository: RecommendationRepository = Depends(get_recommendation_repository)):
    require_role(request, "owner")
    result = await repository.get_by_id(recommendation_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Recommendation not found.")
    require_resource_owner(request, "owner_id", result.owner_id)
    return result

@router.get("/owners/{owner_id}/recommendations", response_model=list[RecommendationResponse])
async def list_owner_recommendations(owner_id: int, request: Request, limit: int = Query(default=50, ge=1, le=100),
                                    repository: RecommendationRepository = Depends(get_recommendation_repository)):
    require_role(request, "owner")
    require_resource_owner(request, "owner_id", owner_id)
    if owner_id <= 0:
        raise HTTPException(status_code=422, detail="owner_id must be positive.")
    return await repository.list_for_owner(owner_id, limit)
