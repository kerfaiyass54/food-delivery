# Food Intelligence API

A layered analytics service. PostgreSQL is the source of truth; Elasticsearch serves search and aggregation queries. The API does not contain SQL or Elasticsearch query-building logic.

## Structure

```text
food-intelligence/
├── src/food_intelligence/
│   ├── api/                 # FastAPI routes and application
│   ├── application/         # Rebuild and query use cases
│   ├── domain/              # Analytics models and repository ports
│   ├── infrastructure/
│   │   ├── postgres/        # Read-only EF Core schema adapter
│   │   └── elasticsearch/   # Mapping, alias lifecycle, search adapter
│   └── config.py
├── tests/
└── pyproject.toml
```

## Run on Windows PowerShell

```powershell
cd food-analysis/food-intelligence
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[test]"
Copy-Item .env.example .env
uvicorn food_intelligence.api.main:app --reload --port 8012
```

Use a dedicated SELECT-only PostgreSQL account. Configure the Elasticsearch URL and admin API key in `.env`. API docs: `http://localhost:8012/docs`.

## API

- `GET /health`
- `POST /api/v1/index/rebuild` — admin-only full snapshot rebuild.
- `GET /api/v1/analytics/overview`
- `GET /api/v1/analytics/top-products?limit=10`
- `GET /api/v1/analytics/by-type`
- `GET /api/v1/search?q=pasta`

## Index lifecycle and performance

Rebuild reads one aggregated PostgreSQL snapshot and writes it to a new Elasticsearch concrete index. Once all documents are indexed and refreshed, an atomic alias swap publishes the complete snapshot. A failed build leaves the previous read index untouched. Stable product IDs are used as Elasticsearch document IDs.

This avoids deleting the live index before a replacement is ready. Set `ELASTICSEARCH_INDEX=food-products-v2` as an alias name; do not point it at a concrete index.

## Metric definitions and caveats

- Purchase units/revenue use recorded Purchase quantities and prices.
- Order units exclude cancelled Orders. Order revenue uses the current Product price because the current order line has no historical price snapshot; it is an estimate, not historical order revenue.
- Product freshness is derived from CookDate.
- No ingredients, allergens, serving sizes, nutrition facts, or ratings are inferred because those fields do not exist in the current Product model.

## Tests

```powershell
pytest -q
python -m compileall -q src tests
```

Unit tests use fakes/mocks; local PostgreSQL and Elasticsearch integration must be tested separately with your own environment.
