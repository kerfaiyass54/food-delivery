# Food.com dataset and model

Dataset: [Food.com Recipes and Interactions](https://www.kaggle.com/datasets/shuyangli94/food-com-recipes-and-user-interactions), by Shuyang Li and collaborators.

The canonical source contains recipe metadata and recipe/user interaction records. This service uses only recipe content fields (name, description, ingredients, tags) and aggregated ratings/counts. It deliberately discards user identifiers and review text. Recipe IDs are external identifiers and are never treated as FoodDelivery Product IDs.

## Download

From PowerShell at the repository root:

```powershell
.ood-mlchef-recommendationsscriptsdownload_foodcom.ps1
```

The expected raw files are:

- `RAW_recipes.csv`
- `RAW_interactions.csv`

The archive is large (reported at roughly 0.89 GB by a dataset catalogue). Do not commit raw data or Kaggle credentials to Git. The downloader places files under the ignored `data/raw/foodcom` directory. Verify the current licence and attribution terms on Kaggle before use, redistribution, or production deployment; a public listing alone is not a licence grant.

## Train and query

Start the API, then use an admin API key to call `POST /api/v1/datasets/foodcom/train`. This builds a sparse TF-IDF matrix, aggregates recipe ratings without retaining user IDs, and persists the model under the ignored `artifacts/` directory.

A chef can query `GET /api/v1/chefs/{chef_id}/recipe-inspiration`. These are external recipe ideas only, not local restaurant menu items, prices, inventory, verified allergen information, or ratings of the local chef.

The Food.com dataset is historical (collected through 2018), so it is used for recipe-content inspiration rather than claims about current popularity or demand.
