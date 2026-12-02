# Chef Product Recommendation Service

## Goal
Recommend what a chef could prepare next, based on their speciality, existing product catalogue, and observed purchase/order demand. This is a decision-support feature, not an automatic menu publisher.

## Existing entity constraints
The current Product entity contains Name, Type, Stock, Price, CookDate, ChefId. Chef contains Speciality and Experience. Purchase contains ProductId, ClientId, Price, Quantity, Date. FoodOrder and OrderProduct provide additional order context.

The schema currently has no recipe ingredients, nutrition, allergens, preparation time, explicit ratings, or recipe category taxonomy. Do not fabricate these features or train a model as if they exist. Add optional product metadata only through a separately reviewed .NET migration and DTO/API change.

## Dataset choice and evaluation
Candidate public dataset: Kaggle Food.com Recipes and Interactions (recipes plus user ratings/reviews). Use it as external recipe-domain pretraining/feature exploration only. Its recipe identifiers and ingredient/tag fields do not map directly to this application's Product rows. Do not merge its user identities or pretend its ratings are ratings of this platform's chefs.

First profile the downloaded dataset (schema, nulls, duplicate recipes, rating distribution, ingredient/tag coverage, license/terms). Persist the exact Kaggle dataset URL, version, download date, and license review in `data/README.md`. Do not commit raw dataset files.

For a first reliable version, build a hybrid recommender:
1. Content-based candidate ranking using product name/type and Chef.Speciality.
2. Demand/popularity features derived from local Purchase and OrderProduct history.
3. Availability and stock constraints from Product.Stock.
4. Optional cold-start similarity features from Food.com recipe text/tags, clearly marked as external and not platform evidence.

Use TF-IDF or sentence embeddings for text similarity and a transparent weighted ranking baseline before trying LightFM/implicit collaborative filtering. Only enable collaborative filtering when interaction volume and user/product coverage pass documented thresholds.

## Suggested ranking signals
- speciality-to-product-type/name similarity
- chef's existing catalogue diversity (avoid recommending duplicates)
- local product demand trend and repeat purchase signals
- stock and historical replenishment context
- price position relative to the chef's current catalogue
- confidence based on sample size and recency

Do not use Chef.Salary or personal client attributes as recommendation quality labels.

## Service structure
```
food-ml/chef-recommendations/
  app/
    api/
    core/
    data/
    features/
    models/
    repositories/
    services/
  artifacts/                 # ignored by git
  data/                      # raw files ignored; README and scripts tracked
  notebooks/
  tests/
  scripts/
  pyproject.toml
  Dockerfile
  .env.example
  README.md
```

## API proposal
- `GET /api/v1/chefs/{chef_id}/recommendations` — ranked candidates and explanations.
- `POST /api/v1/models/train` — protected training operation.
- `GET /api/v1/models/active` — active model metadata and evaluation.
- `POST /api/v1/feedback` — chef accepts/rejects a suggestion; store feedback for later evaluation.

The .NET API should call this service using a typed HttpClient and expose the feature through a chef-authorized endpoint. The Python service must verify the requesting chef identity/authorization; never trust a chef_id supplied by an unauthenticated caller.

## Evaluation
Use a chronological train/validation/test split to prevent future interactions leaking into training. Report Precision@K, Recall@K, MAP@K or NDCG@K, catalogue coverage, diversity, and cold-start performance. Compare against popularity and content-based baselines. Include a minimum-history fallback and explain why each item was recommended.

## Acceptance criteria
- Dataset profiling report and license/attribution review are committed (not raw data).
- Baseline is reproducible with fixed seeds and versioned feature schema.
- Recommendations are filtered for duplicate products and unavailable/zero-stock items.
- Every recommendation includes explanation and confidence/sample context.
- Offline metrics beat or justify the baseline; no claim of production quality without sufficient local interactions.
