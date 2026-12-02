# Food Intelligence API

## Goal
Add a dedicated Python 3.11+ FastAPI service for advanced food/product analytics. Keep the existing `food-analysis/restaurant-analysis` service intact; this service focuses on `Product`, `Chef`, `Purchase`, `FoodOrder`, and `OrderProduct`.

## Architecture
- ASP.NET Core remains the source of truth for transactional data.
- FastAPI reads the shared PostgreSQL database through a read-only database role.
- A background indexing job builds Elasticsearch documents from Products joined to Chefs and aggregated purchase/order facts.
- FastAPI exposes analytical queries and dashboards; it must never write transactional Product, Purchase, or Order rows.
- Use an outbox/event approach from .NET for reliable incremental indexing in a later integration step. Until then, provide an idempotent full/reconciliation indexing command.

## Elasticsearch document
Index name: `food-products-v1`. One document per Product:
- product_id, name, normalized_name, type, chef_id, chef_speciality, chef_experience
- current_price, stock, cooked_at
- total_units_purchased, purchase_count, revenue, distinct_clients
- order_count, last_purchased_at
- derived fields: demand_score, freshness_age_hours, price_band
Do not invent nutrition, ingredients, calories, allergens, ratings, or customer preferences: these fields do not exist in the current C# entities.

## Analytics to implement
1. Product catalogue distribution by Type and Chef.Speciality.
2. Price distribution and outlier detection.
3. Stock versus historical demand and potential stockout signals.
4. Purchase trends by day/week and time windows.
5. Best-selling products by units and revenue.
6. Chef portfolio performance, with minimum sample thresholds.
7. Freshness/age analysis using CookDate; make clear this is a data-age indicator, not food-safety certification.
8. Search and filters by name, type, chef, price range, stock range, and date range.

## API proposal
Prefix: `/api/v1`
- `POST /index/rebuild` — protected admin operation to rebuild the index.
- `POST /index/products/{product_id}` — protected upsert/reindex operation.
- `GET /analytics/overview`
- `GET /analytics/products/top`
- `GET /analytics/products/distribution`
- `GET /analytics/demand`
- `GET /analytics/chefs/{chef_id}`
- `GET /search/products`

Return aggregation windows, applied filters, sample sizes, and generated_at in analytical responses. Handle empty datasets and missing prices explicitly.

## Implementation structure
```
food-analysis/food-intelligence/
  app/
    api/routes/
    core/
    db/
    documents/
    repositories/
    services/
    analytics/
  tests/
  scripts/
  pyproject.toml
  Dockerfile
  .env.example
  README.md
```

Use Pydantic response schemas, SQLAlchemy read models, Elasticsearch's official Python client, dependency-injected sessions/clients, structured logs, and pytest. Keep each route thin and analytics logic in services.

## Security and correctness
- Read-only PostgreSQL credentials for analytics.
- Elasticsearch credentials from environment/secrets, never committed.
- Restrict rebuild/index endpoints to administrators.
- Validate pagination and ranges; cap result sizes.
- Use UTC timestamps and decimal-safe money handling.
- Avoid exposing client names or personal data in aggregate dashboards.
- Add integration tests for empty indexes, missing prices, zero purchases, and partial indexing failures.

## Acceptance criteria
- Local setup documented and health endpoint available.
- Index mapping is explicit and versioned.
- Full rebuild is idempotent.
- Analytics endpoints use Elasticsearch aggregations rather than loading the full catalogue into Python.
- Results can be reconciled against PostgreSQL aggregates.
- Tests cover aggregation correctness and invalid filters.
