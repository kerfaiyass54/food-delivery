import hmac
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, Header, HTTPException, Query

from app.catalog import load_catalog, load_chef
from app.config import get_settings
from app.recommender import recommender

settings = get_settings()
app = FastAPI(title="Chef Recommendation API", version="1.0.0")


def require_admin(x_admin_api_key: str | None = Header(default=None)) -> None:
    expected = settings.admin_api_key.get_secret_value()
    if not x_admin_api_key or not hmac.compare_digest(x_admin_api_key, expected):
        raise HTTPException(status_code=401, detail="Invalid admin API key")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/v1/model/retrain", dependencies=[Depends(require_admin)])
def retrain() -> dict:
    try:
        count = recommender.train(load_catalog())
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not load catalogue or train recommender") from exc
    return {"trained": True, "catalogue_products": count, "trained_at": datetime.now(timezone.utc)}


@app.get("/api/v1/chefs/{chef_id}/suggestions")
def chef_suggestions(
    chef_id: int,
    limit: int = Query(default=8, ge=1, le=30),
) -> dict:
    chef = load_chef(chef_id)
    if chef is None:
        raise HTTPException(status_code=404, detail="Chef not found")
    try:
        suggestions = recommender.recommend(chef, limit)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {
        "chef_id": chef_id,
        "chef_speciality": chef["chef_speciality"],
        "generated_at": datetime.now(timezone.utc),
        "recommendations": suggestions,
        "notice": "Suggestions are catalogue opportunities, not guaranteed demand or quality predictions.",
    }
