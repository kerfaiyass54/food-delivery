# Client Event Recommendation Service

Standalone Python service for event discovery and ML ranking. .NET publishes client budget/city requests to Kafka. Python reads event, ticket and restaurant data from PostgreSQL, ranks eligible events, stores an immutable suggestion snapshot plus an outbox record in MongoDB, and publishes the result to Kafka. .NET retrieves the latest five through the Python read API.

## Run locally (PowerShell)

```powershell
cd food-ai/event-recommendation
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[test]"
Copy-Item .env.example .env
uvicorn event_recommendation.main:app --reload --host 0.0.0.0 --port 8022
```

Start PostgreSQL, MongoDB and Kafka first. Configure `POSTGRES_DSN` for the same database used by FoodDelivery.Api. The current schema stores restaurant address as free text, so city matching currently uses a case-insensitive address match. For reliable production geolocation, add normalized city/coordinates to Restaurant and use a migration/geospatial index.

## Flow

1. .NET publishes `EventRecommendationRequested` to `event.recommendation.requests`, keyed by client ID.
2. Consumer validates message envelope and request fields.
3. PostgreSQL repository retrieves future scheduled events in the requested city/address with ticket price within budget, excluding events already ticketed by that client.
4. Feature builder creates numeric features; ranking model scores candidates. If no trained artifact exists, deterministic ranking is used.
5. MongoDB stores suggestion document and a durable outbox record.
6. Outbox publisher sends `EventRecommendationsGenerated` to `event.recommendation.responses`, then marks the outbox published.
7. .NET calls `GET /api/v1/clients/{clientId}/suggestions?limit=5`.

## ML note

The service supports a scikit-learn model artifact at `MODEL_PATH`. Ticket purchase history is positive implicit feedback. The training script creates unpurchased eligible event/client pairs as weak negatives; this is a modelling assumption, not explicit dislike data. Evaluate the model with temporal splits and ranking metrics before production use. With no artifact, the fallback ranks by budget fit and event popularity.

## API

- `GET /health`
- `GET /api/v1/clients/{client_id}/suggestions?limit=5`

## Kafka contract

Request payload:
```json
{"messageId":"uuid","correlationId":"uuid","messageType":"EventRecommendationRequested","version":1,"payload":{"clientId":12,"budget":80.0,"city":"Stuttgart"}}
```

Response payload contains the same `correlationId`, `clientId`, `generatedAt`, `modelVersion` and ranked `suggestions`. Kafka keys use clientId. Duplicate message IDs are idempotently ignored through the MongoDB requestId unique index.

## Important domain constraints

- Existing Event fields include TicketPrice, Status, Date, Hour and RestaurantId.
- Restaurant currently exposes Address, not a normalized City field.
- Ticket has no inventory/capacity quantity; this service excludes events the client has already booked but cannot infer remaining ticket inventory.
- This service recommends only; actual ticket purchase must revalidate event status and price in the .NET transaction.
