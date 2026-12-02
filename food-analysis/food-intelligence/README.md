# Food Intelligence API

Independent FastAPI service that reads the existing FoodDelivery PostgreSQL schema and indexes derived product metrics into Elasticsearch.

## Run locally

```powershell
cd food-analysis/food-intelligence
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[test]"
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8012
```

Set `DATABASE_URL` to a **read-only PostgreSQL account** and configure Elasticsearch. The service expects the EF Core table names and quoted PascalCase columns defined by `FoodDeliveryDbContext`.

## API

- `GET /health`
- `POST /api/v1/index/rebuild` — requires `X-Admin-Api-Key`; replaces the indexed product snapshot from PostgreSQL, including removal of stale product documents.
- `GET /api/v1/analytics/overview`
- `GET /api/v1/analytics/top-products?limit=10`
- `GET /api/v1/analytics/by-type`
- `GET /api/v1/search?q=pasta`

Metrics use actual Product, Chef, Restaurant, Purchase, FoodOrder, and OrderProduct fields. Revenue from purchases uses the recorded purchase price; order revenue uses the current Product price because the current order line has no price snapshot. This is an estimate, not historical order revenue.

## Test

```powershell
pytest
```

The tests mock Elasticsearch and do not require a running database or Elasticsearch instance.

## Data limitations

The current Product model has no ingredient, allergen, serving-size, nutritional, or rating fields. This service intentionally does not generate those values. Add reviewed source fields and migrations before exposing nutrition/allergen analytics.

## Security

Use a dedicated database role with SELECT-only permissions. Keep credentials in environment variables, rotate the admin API key, restrict network access to Elasticsearch, and put authenticated application-level access in front of analytics endpoints before exposing them to end users.
