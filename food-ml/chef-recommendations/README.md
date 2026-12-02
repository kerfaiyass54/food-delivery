# Chef Recommendation API

A first working recommendation service for chef-facing product ideas. It uses the real local catalogue and purchase/order interactions instead of pretending that an external recipe dataset contains this platform's chef performance.

## Run

```powershell
cd food-ml/chef-recommendations
py -3.11 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -e ".[test]"
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8013
```

Set `DATABASE_URL` to a read-only PostgreSQL connection. Train the in-memory model:

```powershell
$headers = @{ "X-Admin-Api-Key" = "your-admin-key" }
Invoke-RestMethod -Method Post -Uri http://localhost:8013/api/v1/model/retrain -Headers $headers
Invoke-RestMethod http://localhost:8013/api/v1/chefs/1/suggestions
```

Interactive API documentation: `http://localhost:8013/docs`.

## Tests

Run the database-independent recommender tests:

```powershell
python -m pytest -q
python -m compileall -q app tests
```

GitHub Actions runs these checks when files in this service change.

## Model

- TF-IDF vectorization of Product.Name, Product.Type, and Chef.Speciality.
- Demand signal combines actual Purchase.Quantity and non-cancelled OrderProduct.Quantity.
- Ranking combines speciality similarity, log-scaled observed demand, and current reference stock.
- Products owned by the requesting chef are excluded, so suggestions show catalogue examples from other chefs.
- Salary, client weight, nationality, and other personal attributes are not features.
- The model is retrained from the current database catalogue and is held in memory; use a model registry and scheduled retraining for production.

The score is a ranking heuristic, not a calibrated probability. Purchase and order quantities are evidence of observed interactions, not a guarantee of future demand. Reference stock can change after the recommendation is generated.

## Kaggle dataset decision

Candidate for a later recipe-content enrichment experiment: Food.com Recipes and Interactions (commonly listed on Kaggle as `shuyangli94/food-com-recipes-and-user-interactions`). It is a better fit than generic restaurant-review datasets because it contains recipe text and recipe/user interaction records. Before ingestion, verify the current Kaggle dataset version, license, attribution requirements, and column names.

The dataset is not silently mixed into this first implementation: Food.com recipe IDs and ratings do not map to this application's Product IDs or verified chef ratings. The current service therefore learns only from this platform's catalogue and transactions. A later adapter can ingest recipe titles/categories/ingredient text as candidate content, while keeping external ratings clearly separate from local purchase/order signals.

## Limitations

Current Product has no ingredients, allergen metadata, nutrition facts, serving size, or customer rating. Do not infer these. Recommendations are explainable catalogue opportunities, not guaranteed sales or a chef quality score.
