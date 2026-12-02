import hmac
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Query

from food_intelligence.application.use_cases.query_analytics import QueryAnalytics
from food_intelligence.application.use_cases.rebuild_index import RebuildProductIndex
from food_intelligence.config import get_settings
from food_intelligence.infrastructure.elasticsearch.repository import ElasticsearchAnalyticsRepository
from food_intelligence.infrastructure.postgres.repository import PostgresProductAnalyticsRepository

router = APIRouter()
_source = PostgresProductAnalyticsRepository()
_search = ElasticsearchAnalyticsRepository()
_rebuild = RebuildProductIndex(_source, _search)
_queries = QueryAnalytics(_search)


def require_admin(x_admin_api_key: str | None = Header(default=None)) -> None:
    expected = get_settings().admin_api_key.get_secret_value()
    if not x_admin_api_key or not hmac.compare_digest(x_admin_api_key, expected):
        raise HTTPException(status_code=401, detail="Invalid admin API key")


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.post("/api/v1/index/rebuild", dependencies=[Depends(require_admin)])
def rebuild_index() -> dict:
    try:
        result = _rebuild.execute()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not rebuild the analytics index") from exc
    return {
        "indexed": result["indexed"],
        "index": get_settings().elasticsearch_index,
        "completed_at": result["completed_at"],
    }


@router.get("/api/v1/analytics/overview")
def overview() -> dict:
    try:
        return _queries.overview()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/api/v1/analytics/top-products")
def top_products(limit: int = Query(default=10, ge=1, le=100)) -> dict:
    return {"items": _queries.top_products(limit)}


@router.get("/api/v1/analytics/by-type")
def analytics_by_type() -> dict:
    return {"items": _queries.by_type()}


@router.get("/api/v1/search")
def search_products(
    q: str = Query(min_length=1, max_length=120),
    limit: int = Query(default=20, ge=1, le=100),
) -> dict:
    return {"items": _queries.search(q, limit)}
