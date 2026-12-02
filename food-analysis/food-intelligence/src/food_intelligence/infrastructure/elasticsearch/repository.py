import logging
from uuid import uuid4

from elasticsearch import Elasticsearch, helpers

from food_intelligence.config import get_settings

logger = logging.getLogger(__name__)

MAPPING = {
    "properties": {
        "product_id": {"type": "integer"},
        "product_name": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
        "product_type": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
        "stock": {"type": "integer"},
        "price": {"type": "scaled_float", "scaling_factor": 100},
        "cooked_at": {"type": "date"},
        "chef_id": {"type": "integer"},
        "chef_name": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
        "chef_speciality": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
        "restaurant_id": {"type": "integer"},
        "restaurant_name": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
        "purchase_units": {"type": "long"},
        "order_units": {"type": "long"},
        "purchase_revenue": {"type": "double"},
        "order_revenue": {"type": "double"},
        "total_units": {"type": "long"},
        "total_revenue": {"type": "double"},
        "distinct_buyers": {"type": "long"},
        "last_purchase_at": {"type": "date"},
        "freshness_age_hours": {"type": "float"},
        "indexed_at": {"type": "date"},
    }
}


class ElasticsearchAnalyticsRepository:
    """Rebuilds into a staging index and switches the read alias atomically."""

    def __init__(self) -> None:
        settings = get_settings()
        kwargs = {}
        if settings.elasticsearch_username and settings.elasticsearch_password:
            kwargs["basic_auth"] = (
                settings.elasticsearch_username,
                settings.elasticsearch_password.get_secret_value(),
            )
        self._client = Elasticsearch(settings.elasticsearch_url, **kwargs)
        self._alias = settings.elasticsearch_index

    def close(self) -> None:
        self._client.close()

    def rebuild(self, documents: list[dict]) -> int:
        staging = f"{self._alias}-build-{uuid4().hex}"
        self._client.indices.create(index=staging, mappings=MAPPING)
        try:
            actions = (
                {"_index": staging, "_id": str(doc["product_id"]), "_source": doc}
                for doc in documents
            )
            succeeded, errors = helpers.bulk(
                self._client, actions, raise_on_error=False, request_timeout=120
            )
            if errors:
                raise RuntimeError(f"Elasticsearch rejected {len(errors)} product documents")
            self._client.indices.refresh(index=staging)

            try:
                existing = self._client.indices.get_alias(name=self._alias)
            except Exception as exc:
                if getattr(exc, "status_code", None) != 404:
                    raise
                existing = {}

            actions = [
                {"remove": {"index": old_index, "alias": self._alias}}
                for old_index in existing
            ]
            actions.append({"add": {"index": staging, "alias": self._alias}})
            self._client.indices.update_aliases(actions=actions)
        except Exception:
            self._client.indices.delete(index=staging, ignore_unavailable=True)
            raise

        # The alias now points at the new complete snapshot. Cleanup failure must
        # never delete the live index or turn a successful swap into a failed rebuild.
        for old_index in existing:
            try:
                self._client.indices.delete(index=old_index, ignore_unavailable=True)
            except Exception:
                logger.warning("Could not clean up previous analytics index %s", old_index, exc_info=True)
        return succeeded

    def _search(self, **kwargs) -> dict:
        if not self._client.indices.exists_alias(name=self._alias):
            raise RuntimeError("Analytics index is not built. Run the protected rebuild endpoint first.")
        return self._client.search(index=self._alias, **kwargs)

    def overview(self) -> dict:
        result = self._search(
            size=0,
            aggs={
                "products": {"value_count": {"field": "product_id"}},
                "in_stock": {"filter": {"range": {"stock": {"gt": 0}}}},
                "out_of_stock": {"filter": {"term": {"stock": 0}}},
                "units": {"sum": {"field": "total_units"}},
                "revenue": {"sum": {"field": "total_revenue"}},
            },
        )
        aggs = result["aggregations"]
        return {
            "products": int(aggs["products"]["value"]),
            "in_stock_products": int(aggs["in_stock"]["doc_count"]),
            "out_of_stock_products": int(aggs["out_of_stock"]["doc_count"]),
            "total_units_sold": int(aggs["units"]["value"]),
            "total_revenue": float(aggs["revenue"]["value"]),
        }

    def top_products(self, limit: int) -> list[dict]:
        result = self._search(
            size=limit,
            sort=[{"total_units": "desc"}],
            query={"match_all": {}},
            source_includes=[
                "product_id", "product_name", "product_type", "chef_name",
                "stock", "total_units", "total_revenue",
            ],
        )
        return [hit["_source"] for hit in result["hits"]["hits"]]

    def by_type(self) -> list[dict]:
        result = self._search(
            size=0,
            aggs={
                "types": {
                    "terms": {"field": "product_type.keyword", "size": 50},
                    "aggs": {
                        "units": {"sum": {"field": "total_units"}},
                        "revenue": {"sum": {"field": "total_revenue"}},
                    },
                }
            },
        )
        return result["aggregations"]["types"]["buckets"]

    def search(self, query: str, limit: int) -> list[dict]:
        result = self._search(
            size=limit,
            query={
                "multi_match": {
                    "query": query,
                    "fields": [
                        "product_name^3", "product_type^2", "chef_name",
                        "chef_speciality", "restaurant_name",
                    ],
                    "fuzziness": "AUTO",
                }
            },
        )
        return [hit["_source"] for hit in result["hits"]["hits"]]
