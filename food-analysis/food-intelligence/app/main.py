import hmac
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, Header, HTTPException, Query

from app.config import get_settings
from app.repository import fetch_product_documents
from app.schemas import AnalyticsOverview, ReindexResponse
from app.search_index import bulk_index, ensure_index, get_client

settings = get_settings()
app = FastAPI(title=settings.app_name, version="1.0.0")


def require_admin(x_admin_api_key: str | None = Header(default=None)) -> None:
    expected = settings.admin_api_key.get_secret_value()
    if not x_admin_api_key or not hmac.compare_digest(x_admin_api_key, expected):
        raise HTTPException(status_code=401, detail="Invalid admin API key")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/v1/index/rebuild", response_model=ReindexResponse, dependencies=[Depends(require_admin)])
def rebuild_index() -> ReindexResponse:
    documents = fetch_product_documents()
    client = get_client()
    try:
        count = bulk_index(documents, client, settings.elasticsearch_index)
    finally:
        client.close()
    return ReindexResponse(indexed=count, index=settings.elasticsearch_index, completed_at=datetime.now(timezone.utc))


@app.get("/api/v1/analytics/overview", response_model=AnalyticsOverview)
def overview() -> AnalyticsOverview:
    client = get_client()
    try:
        ensure_index(client, settings.elasticsearch_index)
        result = client.search(
            index=settings.elasticsearch_index,
            size=0,
            aggs={
                "products": {"value_count": {"field": "product_id"}},
                "in_stock": {"filter": {"range": {"stock": {"gt": 0}}}},
                "out_of_stock": {"filter": {"term": {"stock": 0}}},
                "units": {"sum": {"field": "total_units"}},
                "revenue": {"sum": {"field": "total_revenue"}},
            },
        )
    finally:
        client.close()
    aggs = result["aggregations"]
    return AnalyticsOverview(
        products=int(aggs["products"]["value"]),
        in_stock_products=int(aggs["in_stock"]["doc_count"]),
        out_of_stock_products=int(aggs["out_of_stock"]["doc_count"]),
        total_units_sold=int(aggs["units"]["value"]),
        total_revenue=float(aggs["revenue"]["value"]),
    )


@app.get("/api/v1/analytics/top-products")
def top_products(limit: int = Query(default=10, ge=1, le=100)) -> dict:
    client = get_client()
    try:
        ensure_index(client, settings.elasticsearch_index)
        result = client.search(
            index=settings.elasticsearch_index,
            size=limit,
            sort=[{"total_units": "desc"}],
            query={"match_all": {}},
            source_includes=["product_id", "product_name", "product_type", "chef_name", "stock", "total_units", "total_revenue"],
        )
    finally:
        client.close()
    return {"items": [hit["_source"] for hit in result["hits"]["hits"]]}


@app.get("/api/v1/analytics/by-type")
def analytics_by_type() -> dict:
    client = get_client()
    try:
        ensure_index(client, settings.elasticsearch_index)
        result = client.search(
            index=settings.elasticsearch_index,
            size=0,
            aggs={
                "types": {
                    "terms": {"field": "product_type", "size": 50},
                    "aggs": {
                        "units": {"sum": {"field": "total_units"}},
                        "revenue": {"sum": {"field": "total_revenue"}},
                    },
                }
            },
        )
    finally:
        client.close()
    return {"items": result["aggregations"]["types"]["buckets"]}


@app.get("/api/v1/search")
def search_products(q: str = Query(min_length=1, max_length=120), limit: int = Query(default=20, ge=1, le=100)) -> dict:
    client = get_client()
    try:
        ensure_index(client, settings.elasticsearch_index)
        result = client.search(
            index=settings.elasticsearch_index,
            size=limit,
            query={
                "multi_match": {
                    "query": q,
                    "fields": ["product_name^3", "product_type^2", "chef_name", "chef_speciality", "restaurant_name"],
                    "fuzziness": "AUTO",
                }
            },
        )
    finally:
        client.close()
    return {"items": [hit["_source"] for hit in result["hits"]["hits"]]}
