# Owner Agentic Meal Recommendation

A standalone FastAPI application that coordinates independent agents to prepare a meal/command proposal for an owner. It does not create commands or deliveries. The C# FoodDelivery API remains the source of truth for restaurant schedule, product catalogue, stock, client profile and budget.

## Architecture

```text
src/meal_recommendation/
├── api/                 # HTTP endpoints, transport schemas and dependencies
├── application/         # Use case, command DTO and focused agents
│   └── agents/          # Schedule, existing-meals and quantity/budget agents
├── core/                # Centralized configuration
├── domain/              # Recommendation aggregate and ports
├── infrastructure/      # MongoDB and Kafka adapters
└── main.py              # Composition root and lifecycle
```

The use case coordinates agents; agents depend on a request/reply port; Kafka and MongoDB are infrastructure adapters. The schedule agent validates the actual restaurant hours and operating days returned by the menu agent. Preference keywords rank candidates; they are not ingredient or allergen verification. The quantity agent caps total planned quantities at the requested portion count and reports any portions the budget cannot cover. Each Kafka agent has its own RPC client, consumer group, response topic and pending correlation map.

## Flow
1. The owner submits client, date, start time, duration, party size and preferences.
2. Existing-meals and quantity/budget agents issue independent Kafka requests in parallel.
3. The C# bridge reads menu/schedule and client budget/stock from PostgreSQL and replies with the original request and correlation IDs.
4. The schedule agent validates the selected window against the restaurant's configured opening hours and operating days.
5. The use case persists a proposal in MongoDB. The owner reviews it and separately uses the existing command workflow.

## Run (PowerShell)
```powershell
cd food-ai/owner-meal-recommendation
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[test]"
copy .env.example .env
uvicorn meal_recommendation.main:app --reload --host 0.0.0.0 --port 8016
pytest
```

MongoDB, Kafka and the C# API must be reachable. Configure identical Kafka topic names on both sides.

## API
- `POST /api/v1/recommendations`
- `GET /api/v1/recommendations/{recommendation_id}`
- `GET /api/v1/owners/{owner_id}/recommendations?limit=50`
- `GET /health`

## Request/reply contract
Requests carry `requestId`, `correlationId`, `replyTo`, `commandId` and `payload`. Replies echo both IDs. A response is resolved only against the pending future registered for its correlation ID in that agent's dedicated consumer. Late or unknown replies are ignored; timeouts and downstream errors are surfaced.

## Production considerations
Use authenticated owner/client claims rather than caller-supplied IDs, verify owner/client relationships in the C# service, and add idempotency keys for recommendation generation. The recommendation is advisory only; stock and prices must be revalidated by the normal command workflow before order creation.

## C# Kafka bridge

The bridge lives in `FoodDelivery.Api/Services/AgentKafkaBridge/` and is split by responsibility:

- `AgentKafkaBridgeService`: consumes requests and commits offsets only after a response is published.
- `AgentRequestDispatcher`: validates and routes each request to the matching application handler.
- `Contracts/`: request and response envelopes.
- `Handlers/MenuLookupHandler`: reads available products and persisted restaurant hours/operating days.
- `Handlers/ClientBudgetHandler`: reads the selected client's budget and stock/price catalogue.
- `Kafka/KafkaAgentResponsePublisher`: serializes and publishes the correlated response.

Configure the API with `FoodDelivery.Api/.env.kafka.example` (use ASP.NET Core environment-variable keys with double underscores). The default topic names match `.env.example`. Start Kafka, MongoDB and PostgreSQL, then start the C# API and this Python service. The bridge uses the existing EF Core entities and does not add or modify entities, DTOs, migrations or snapshots.
