# Command Description Service

A separate FastAPI bounded context for client-authored instructions attached to an already-created command. It never creates or updates commands, products or deliveries; the C# FoodDelivery API remains their source of truth.

## Module structure

```text
src/command_descriptions/
├── api/             # HTTP routes, schemas, dependencies and health
├── application/     # Use cases and business validation
├── core/            # Centralized configuration
├── domain/          # Domain entity and repository port
├── infrastructure/  # MongoDB adapters
└── main.py          # Composition root and lifecycle
```

## API
- `POST /api/v1/commands/{command_id}/description`
- `GET /api/v1/owners/{owner_id}/command-descriptions?limit=50`
- `GET /api/v1/clients/{client_id}/command-descriptions?limit=50`
- `GET /health`

MongoDB enforces one current description per command with a unique index. Repeated submissions update that description. Lists are bounded and indexed.

## Run locally (PowerShell)
```powershell
cd food-ai/command-descriptions
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[test]"
copy .env.example .env
uvicorn command_descriptions.main:app --reload --host 0.0.0.0 --port 8015
pytest
```

Before production exposure, replace caller-supplied IDs with authenticated claims and verify command ownership against the C# service. The current demo UI still uses the repository's ID-based configuration; those IDs are not an authorization boundary.
