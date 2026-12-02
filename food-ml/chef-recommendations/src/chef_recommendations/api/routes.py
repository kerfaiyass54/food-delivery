import hmac
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, Depends, Header, HTTPException, Query

from chef_recommendations.api.dependencies import (
    get_catalogue_cache,
    get_product_recommender,
    get_product_content_model,
    get_repository,
)
from chef_recommendations.application.recommend_recipes import RecommendRecipes
from chef_recommendations.config import get_settings
from chef_recommendations.infrastructure.datasets.foodcom import load_foodcom_recipes
from chef_recommendations.infrastructure.ml.foodcom_model import FoodComRecipeModel

router = APIRouter()


@lru_cache(maxsize=4)
def _load_foodcom_model(artifact_path: str, modified_ns: int) -> FoodComRecipeModel:
    return FoodComRecipeModel.load(Path(artifact_path))


def require_admin(x_admin_api_key: str | None = Header(default=None)) -> None:
    expected = get_settings().admin_api_key.get_secret_value()
    if not x_admin_api_key or not hmac.compare_digest(x_admin_api_key, expected):
        raise HTTPException(status_code=401, detail="Invalid admin API key")


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.post("/api/v1/catalogue/refresh", dependencies=[Depends(require_admin)])
def refresh_catalogue() -> dict:
    cache = get_catalogue_cache()
    candidates = cache.list_candidates(force_refresh=True)
    return {
        "refreshed": True,
        "catalogue_products": len(candidates),
        "refreshed_at": datetime.now(timezone.utc),
    }


@router.get("/api/v1/chefs/{chef_id}/suggestions")
def chef_suggestions(
    chef_id: int,
    limit: int = Query(default=8, ge=1, le=30),
) -> dict:
    repository = get_repository()
    chef = repository.get_chef(chef_id)
    if chef is None:
        raise HTTPException(status_code=404, detail="Chef not found")
    catalogue = get_catalogue_cache()
    candidates = catalogue.list_candidates()
    content_model = get_product_content_model()
    content_model.fit_if_changed(candidates, revision=catalogue.revision)
    similarities = content_model.similarities(chef.speciality)
    recommendations = get_product_recommender().execute(
        chef, candidates, limit, similarities=similarities
    )
    return {
        "chef_id": chef_id,
        "chef_speciality": chef.speciality,
        "generated_at": datetime.now(timezone.utc),
        "recommendations": [
            {
                "product_id": item.product_id,
                "suggested_product": item.product_name,
                "product_type": item.product_type,
                "reference_chef": item.reference_chef,
                "price": str(item.price) if item.price is not None else None,
                "reference_stock": item.available_stock,
                "observed_demand_units": item.observed_demand,
                "score": item.score,
                "reasons": list(item.reasons),
            }
            for item in recommendations
        ],
        "notice": "Scores are ranking signals, not probabilities or guarantees of future demand.",
    }


@router.post("/api/v1/datasets/foodcom/train", dependencies=[Depends(require_admin)])
def train_foodcom_model() -> dict:
    settings = get_settings()
    try:
        recipes = load_foodcom_recipes(settings.data_dir)
        model = FoodComRecipeModel()
        count = model.fit(recipes)
        settings.model_dir.mkdir(parents=True, exist_ok=True)
        model.save(settings.model_dir / "foodcom-recipes.joblib")
        _load_foodcom_model.cache_clear()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {
        "trained": True,
        "recipes": count,
        "artifact": str(settings.model_dir / "foodcom-recipes.joblib"),
        "trained_at": datetime.now(timezone.utc),
    }


@router.get("/api/v1/chefs/{chef_id}/recipe-inspiration")
def chef_recipe_inspiration(
    chef_id: int,
    limit: int = Query(default=10, ge=1, le=30),
) -> dict:
    repository = get_repository()
    chef = repository.get_chef(chef_id)
    if chef is None:
        raise HTTPException(status_code=404, detail="Chef not found")
    settings = get_settings()
    artifact = settings.model_dir / "foodcom-recipes.joblib"
    if not artifact.is_file():
        raise HTTPException(
            status_code=503,
            detail="Food.com model is not trained. Download the dataset and call the admin training endpoint.",
        )
    model = _load_foodcom_model(str(artifact), artifact.stat().st_mtime_ns)
    return {
        "chef_id": chef_id,
        "chef_speciality": chef.speciality,
        "recommendations": RecommendRecipes(model).execute(chef.speciality, limit),
        "notice": "External recipes are inspiration only; they are not local menu items, prices, or chef ratings.",
    }
