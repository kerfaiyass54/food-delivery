# Owner Agentic Meal Recommendation

A separate Python service that helps an owner discover a suitable meal/command proposal. It does not create an order and does not manage deliveries.

## Workflow

1. The API validates the requested date, time, duration, party size, and budget.
2. The schedule agent validates the requested time window.
3. The existing-meals agent asks the C# FoodDelivery service for the current available meals through Kafka.
4. The quantity/budget agent asks the C# FoodDelivery service for client budget and quantity context through Kafka.
5. The orchestrator combines both correlated replies into a recommendation and stores the result in MongoDB.

The C# service remains the source of truth for menu, stock, client and budget information. This Python service stores recommendation workflow results only.

## Run

```bash
cd food-ai/owner-meal-recommendation
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -e ".[test]"
cp .env.example .env
uvicorn meal_recommendation.main:app --reload --port 8016
```

Kafka and MongoDB must be reachable. Configure the topic names to match the C# Kafka consumers/producers. The C# side must preserve the incoming `correlationId` and `requestId` in its response.

## Kafka request/reply contract

Request envelope:
```json
{
  "requestId": "unique-request-uuid",
  "correlationId": "unique-correlation-uuid",
  "replyTo": "food.menu.lookup.responses",
  "commandId": 123,
  "payload": { "ownerId": 1, "requestedDate": "2026-12-10" }
}
```

Response envelope:
```json
{
  "requestId": "same-request-id",
  "correlationId": "same-correlation-id",
  "status": "success",
  "data": {}
}
```

The quantity/budget agent receives the selected `clientId`, requested portions, date, and preferences; it must retrieve the client budget from the C# service rather than accepting a budget supplied by the UI. There are two independent RPC clients and response consumers: the menu agent consumes only the menu response topic; the budget agent consumes only the budget response topic. Each maintains a pending-future map keyed by its unique correlation ID and resolves only the matching future. Unmatched/late replies are ignored. Requests have a timeout and are never completed by another agent's reply.

## API

- `POST /api/v1/recommendations` with `ownerId`, `clientId`, `requestedDate`, `startTime`, `scheduleStart`, `scheduleEnd`, `durationMinutes`, `peopleCount`, and optional `preferences`.
- `GET /api/v1/recommendations/{recommendation_id}`
- `GET /api/v1/owners/{owner_id}/recommendations`
- `GET /health`

The API produces a recommendation proposal only. The owner must review it and use the existing order workflow separately.

## Start the C# Kafka bridge

The branch also adds `FoodDelivery.Api/Services/AgentKafkaBridgeService.cs`. The hosted service consumes both request topics, queries the existing PostgreSQL entities, and publishes replies with the original `requestId` and `correlationId`. It reads real restaurant opening hours and operating/off days for schedule validation, and reads `Client.Budget` plus available product stock/prices for the quantity plan. No entity, DTO, migration, or EF snapshot is changed.

Configure the C# API with the values in `FoodDelivery.Api/.env.kafka.example` (ASP.NET Core environment-variable form uses double underscores), start Kafka, then start the C# API. Start this Python service after Kafka is reachable. The Python service uses the same topic names from `.env.example`.

The menu reply's `data` contains `meals` and `restaurantSchedule`. The budget reply's `data` contains `budget`, `currency`, `quantityPlan`, `estimatedTotal`, and `remainingBudget`. The orchestrator uses the restaurant schedule from the menu reply and the client budget from the budget reply; the owner does not manually enter a budget.
