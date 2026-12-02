from fastapi import APIRouter, Depends, HTTPException, Query, status
from ..application.command_description_service import CommandDescriptionService
from .dependencies import get_command_description_service
from .schemas import CommandDescriptionResponse, SubmitDescriptionRequest

router = APIRouter(prefix="/api/v1", tags=["command-descriptions"])

@router.post("/commands/{command_id}/description", response_model=CommandDescriptionResponse,
             status_code=status.HTTP_201_CREATED)
async def submit_description(command_id: int, payload: SubmitDescriptionRequest,
                              service: CommandDescriptionService = Depends(get_command_description_service)):
    if command_id <= 0:
        raise HTTPException(status_code=422, detail="command_id must be positive.")
    try:
        return await service.submit(command_id, payload.client_id, payload.owner_id, payload.description)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.get("/owners/{owner_id}/command-descriptions", response_model=list[CommandDescriptionResponse])
async def list_owner_descriptions(owner_id: int, limit: int = Query(default=50, ge=1, le=100),
                                  service: CommandDescriptionService = Depends(get_command_description_service)):
    if owner_id <= 0:
        raise HTTPException(status_code=422, detail="owner_id must be positive.")
    return await service.list_for_owner(owner_id, limit)

@router.get("/clients/{client_id}/command-descriptions", response_model=list[CommandDescriptionResponse])
async def list_client_descriptions(client_id: int, limit: int = Query(default=50, ge=1, le=100),
                                   service: CommandDescriptionService = Depends(get_command_description_service)):
    if client_id <= 0:
        raise HTTPException(status_code=422, detail="client_id must be positive.")
    return await service.list_for_client(client_id, limit)
