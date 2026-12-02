# Chef Recommendation Service

A layered Python service with two deliberately separate recommendation capabilities:

1. **Local product opportunities** — ranks real FoodDelivery products for a chef using local product text, observed purchase/order quantities, and current stock.
2. **External recipe inspiration** — recommends Food.com recipes by content similarity to a chef's speciality. External recipe IDs and ratings are never mapped to local products or chef quality.

## Project structure

```text
chef-recommendations/
├── src/chef_recommendations/
│   ├── api/                 # FastAPI app, routes, dependency wiring
│   ├── application/         # Use cases and catalogue cache
│   ├── domain/              # Typed domain models and repository ports
│   ├── infrastructure/
│   │   ├── postgres/        # Read-only SQL adapter
│   │   ├── ml/              # Sparse TF-IDF model + artifact persistence
│   │   └── datasets/        # Food.com CSV adapter
│   └── config.py
├── scripts/                 # Reproducible dataset acquisition
├── tests/
├── data/                    # Downloaded data (git-ignored)
└── artifacts/               # Trained models (git-ignored)
```

## Run on Windows PowerShell

```powershell
cd food-ml/chef-recommendations
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[test]"
Copy-Item .env.example .env
uvicorn chef_recommendations.api.main:app --reload --port 8013
```

Configure `DATABASE_URL` and `ADMIN_API_KEY` in `.env`. Use a PostgreSQL role with SELECT-only permissions. API docs: `http://localhost:8013/docs`.

## Endpoints

- `GET /health`
- `POST /api/v1/catalogue/refresh` — admin-only refresh of the short-lived local catalogue cache.
- `GET /api/v1/chefs/{chef_id}/suggestions?limit=8` — local product opportunities.
- `POST /api/v1/datasets/foodcom/train` — admin-only Food.com model training and artifact persistence.
- `GET /api/v1/chefs/{chef_id}/recipe-inspiration?limit=10` — external recipe inspiration.

## Local product ranking

The local use case combines sparse TF-IDF content similarity over product name/type/chef speciality, log-scaled observed purchase/order units, and current stock. It excludes the requesting chef's own products. This is a deterministic ranking heuristic, not a trained sales forecast, probability, or chef-performance score. No customer personal data is used.

The catalogue is cached briefly to avoid repeated full SQL scans. Refresh it after catalogue changes. Order quantities exclude cancelled orders.

## Food.com recipe dataset

The selected dataset is [Food.com Recipes and Interactions](https://www.kaggle.com/datasets/shuyangli94/food-com-recipes-and-user-interactions). It is suitable for recipe-content inspiration because it contains recipe names, descriptions, ingredients, tags, and recipe interaction ratings. It is not a source of local restaurant stock, local menu prices, or chef ratings.

Follow [the dataset download instructions](src/chef_recommendations/infrastructure/ml/README.md). Raw files are intentionally not committed: the archive is large, Kaggle access uses the user's own credentials, and the dataset's current licence/attribution terms must be checked on its Kaggle page before redistribution or deployment. The download script places the two canonical files in the ignored `data/raw/foodcom/` folder.

The pipeline aggregates ratings per recipe while discarding user IDs and review text. A sparse TF-IDF matrix is persisted to the ignored `artifacts/` folder. Recipe similarity is only an inspiration signal; the source data is historical and does not establish current popularity.

## Tests

```powershell
pytest -q
python -m compileall -q src tests
```

GitHub Actions runs tests and compile checks. The tests do not require a live PostgreSQL server or Kaggle credentials.
