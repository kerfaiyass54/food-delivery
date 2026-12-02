from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from ..security import require_resource_owner, require_role
from ..application.command_description_service import CommandDescriptionService
from .dependencies import get_command_description_service
from .schemas import CommandDescriptionResponse, SubmitDescriptionRequest

router = APIRouter(prefix="/api/v1", tags=["command-descriptions"])

@router.put("/commands/{command_id}/description", response_model=CommandDescriptionResponse,
            status_code=status.HTTP_200_OK)
async def submit_description(command_id: int, payload: SubmitDescriptionRequest, request: Request,
                              service: CommandDescriptionService = Depends(get_command_description_service)):
    require_role(request, "client")
    require_resource_owner(request, "client_id", payload.client_id)
    if command_id <= 0:
        raise HTTPException(status_code=422, detail="command_id must be positive.")
    try:
        return await service.submit(command_id, payload.client_id, payload.owner_id, payload.description)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.get("/owners/{owner_id}/command-descriptions", response_model=list[CommandDescriptionResponse])
async def list_owner_descriptions(owner_id: int, request: Request, limit: int = Query(default=50, ge=1, le=100),
                                  service: CommandDescriptionService = Depends(get_command_description_service)):
    require_role(request, "owner")
    require_resource_owner(request, "owner_id", owner_id)
    if owner_id <= 0:
        raise HTTPException(status_code=422, detail="owner_id must be positive.")
    return await service.list_for_owner(owner_id, limit)

@router.get("/clients/{client_id}/command-descriptions", response_model=list[CommandDescriptionResponse])
async def list_client_descriptions(client_id: int, request: Request, limit: int = Query(default=50, ge=1, le=100),
                                   service: CommandDescriptionService = Depends(get_command_description_service)):
    require_role(request, "client")
    require_resource_owner(request, "client_id", client_id)
    if client_id <= 0:
        raise HTTPException(status_code=422, detail="client_id must be positive.")
    return await service.list_for_client(client_id, limit)
