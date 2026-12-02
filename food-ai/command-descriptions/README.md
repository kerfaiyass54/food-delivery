# Command Description Service

A standalone FastAPI service that stores the client's natural-language description for an already-created command. It does not create or mutate FoodDelivery orders, products, deliveries, or EF Core entities.

## Responsibilities

- Accept a description associated with an existing `commandId` and `clientId`.
- Persist descriptions in its own MongoDB collection.
- Let the owner retrieve descriptions for commands belonging to their owner context.
- Keep this concern separate from the C# order and delivery lifecycle.

## Run locally

```bash
cd food-ai/command-descriptions
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -e ".[test]"
cp .env.example .env
uvicorn command_descriptions.main:app --reload --port 8015
```

Set `MONGODB_URL` to a reachable MongoDB instance. The service creates a unique index on `commandId` so one command has one current description.

## API

- `POST /api/v1/commands/{command_id}/description` — JSON: `{ "clientId": 12, "ownerId": 3, "description": "..." }`
- `GET /api/v1/owners/{owner_id}/command-descriptions` — owner inbox, newest first.
- `GET /api/v1/clients/{client_id}/command-descriptions` — client's submitted descriptions.
- `GET /health` — process health.

All IDs are validated as positive integers. Description text is trimmed and bounded. The API intentionally requires the client and owner IDs in the request, matching the current demo application's ID-based client/owner configuration. Before production exposure, replace these caller-supplied IDs with authenticated claims and verify command ownership against the C# API.

## Data ownership

MongoDB stores only the description document and timestamps. The C# API remains the source of truth for command/order details and deliveries. No order-delivery relationship or EF migration is introduced.
