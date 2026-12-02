from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import DuplicateKeyError

from .config import settings
from .repository import CommandDescriptionRepository
from .schemas import SubmitDescriptionRequest


@asynccontextmanager
async def lifespan(app: FastAPI):
    client = AsyncIOMotorClient(settings.mongodb_url, serverSelectionTimeoutMS=5000)
    database = client[settings.mongodb_database]
    repository = CommandDescriptionRepository(database[settings.mongodb_collection])
    await repository.ensure_indexes()
    app.state.mongo_client = client
    app.state.descriptions = repository
    try:
        yield
    finally:
        client.close()


app = FastAPI(title="Food Delivery - Command Descriptions", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.get("/health")
async def health(request: Request):
    await request.app.state.mongo_client.admin.command("ping")
    return {"status": "healthy", "service": settings.service_name}


@app.post("/api/v1/commands/{command_id}/description", status_code=201)
async def submit_description(command_id: int, payload: SubmitDescriptionRequest, request: Request):
    if command_id <= 0:
        raise HTTPException(status_code=422, detail="command_id must be positive.")
    if len(payload.description) > settings.max_description_length:
        raise HTTPException(status_code=422, detail="Description is too long.")
    try:
        return await request.app.state.descriptions.upsert(
            command_id, payload.client_id, payload.owner_id, payload.description
        )
    except DuplicateKeyError as exc:
        raise HTTPException(status_code=409, detail="A description already exists for this command.") from exc


@app.get("/api/v1/owners/{owner_id}/command-descriptions")
async def owner_descriptions(owner_id: int, request: Request, limit: int = 100):
    if owner_id <= 0:
        raise HTTPException(status_code=422, detail="owner_id must be positive.")
    return await request.app.state.descriptions.list_for_owner(owner_id, min(max(limit, 1), 100))


@app.get("/api/v1/clients/{client_id}/command-descriptions")
async def client_descriptions(client_id: int, request: Request, limit: int = 100):
    if client_id <= 0:
        raise HTTPException(status_code=422, detail="client_id must be positive.")
    return await request.app.state.descriptions.list_for_client(client_id, min(max(limit, 1), 100))
