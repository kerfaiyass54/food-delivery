# Agentic Meal Planner

A layered Python service using LangGraph to create a **preview** from the real FoodDelivery menu. It does not create orders and does not infer medical or nutritional needs.

## Structure

```text
meal-planner/
├── src/meal_planner/
│   ├── api/                 # HTTP schemas, routes, FastAPI application
│   ├── application/         # LangGraph orchestration and scheduling policies
│   ├── domain/              # Menu models, availability rules, ports
│   ├── infrastructure/
│   │   ├── postgres/        # Read-only menu repository
│   │   └── menu_cache.py    # Shared short-lived catalogue snapshot
│   └── config.py
├── tests/
└── pyproject.toml
```

## Run on Windows PowerShell

```powershell
cd food-ai/meal-planner
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[test]"
Copy-Item .env.example .env
uvicorn meal_planner.api.main:app --reload --port 8014
```

Configure `DATABASE_URL` in `.env`. Use a SELECT-only PostgreSQL account. API docs: `http://localhost:8014/docs`.

## Workflow responsibilities

1. **Restaurant/menu node:** fetches one menu snapshot, cached briefly, and evaluates open status, weekday, off days, opening hours, stock and price.
2. **Preference node:** ranks items using only the client's explicitly supplied text preferences. If there are no matches, it retains the broader available menu and explains why.
3. **Budget node:** allocates at most one unique product per day, respects the caller-supplied budget, and prefers menu-type variety when prices allow it.

The nodes are orchestrated by LangGraph, while business rules live in testable application/domain modules. No LLM key is required for this deterministic workflow.

## Request

```json
{
  "start_date": "2026-12-03",
  "days": 3,
  "budget_limit": 45.00,
  "preferred_terms": ["pasta", "Italian"],
  "requested_time": "18:30:00"
}
```

Send to `POST /api/v1/meal-plans/preview`. The caller supplies the budget; the service does not read client weight or profile details. Dates must be today or within the next 90 days. The API returns a preview only.

## Efficiency and consistency

- One SQL catalogue read is reused across requests for the configured TTL (`MENU_CACHE_TTL_SECONDS`, default 30).
- Each preview filters the in-memory snapshot for all requested dates; no per-day SQL queries.
- Menu candidates are scanned once per date by the budget allocator rather than repeatedly sorted.
- The API caps plan horizon at seven days and budget at 10,000 currency units to bound work.
- Cache invalidation/reload and database read errors are explicit infrastructure concerns, not hidden inside agent nodes.

## Data limits

- Product has no verified ingredients, allergens, nutrition facts, serving sizes, or customer ratings. The planner cannot certify nutrition balance or allergen suitability.
- Client.Weight is not queried or used. The service does not provide weight-loss, calorie-target, or medical advice.
- Restaurant status uses the existing enum value `2` for Open. Overnight hours are associated with the weekday on which the restaurant opened.
- Product price and stock can change after a preview; it is not a reservation or stock guarantee.

## Tests

```powershell
pytest -q
python -m compileall -q src tests
```

Unit tests use fake menu repositories/data and do not require a live PostgreSQL server.
