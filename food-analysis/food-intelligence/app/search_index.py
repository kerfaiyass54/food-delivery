from elasticsearch import Elasticsearch, helpers

from app.config import get_settings


MAPPING = {
    "properties": {
        "product_id": {"type": "integer"},
        "product_name": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
        "product_type": {"type": "keyword"},
        "stock": {"type": "integer"},
        "price": {"type": "scaled_float", "scaling_factor": 100},
        "cooked_at": {"type": "date"},
        "chef_id": {"type": "integer"},
        "chef_name": {"type": "keyword"},
        "chef_speciality": {"type": "keyword"},
        "restaurant_id": {"type": "integer"},
        "restaurant_name": {"type": "keyword"},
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


def get_client() -> Elasticsearch:
    settings = get_settings()
    kwargs = {}
    if settings.elasticsearch_username and settings.elasticsearch_password:
        kwargs["basic_auth"] = (
            settings.elasticsearch_username,
            settings.elasticsearch_password.get_secret_value(),
        )
    return Elasticsearch(settings.elasticsearch_url, **kwargs)


def ensure_index(client: Elasticsearch, index: str) -> None:
    if not client.indices.exists(index=index):
        client.indices.create(index=index, mappings=MAPPING)


def bulk_index(documents: list[dict], client: Elasticsearch, index: str) -> int:
    ensure_index(client, index)
    # A rebuild must also remove products deleted from PostgreSQL.
    client.delete_by_query(
        index=index,
        query={"match_all": {}},
        conflicts="proceed",
        refresh=True,
    )
    if not documents:
        return 0

    actions = (
        {"_index": index, "_id": str(document["product_id"]), "_source": document}
        for document in documents
    )
    succeeded, errors = helpers.bulk(client, actions, raise_on_error=False)
    if errors:
        raise RuntimeError(f"Elasticsearch failed to index {len(errors)} product documents")
    client.indices.refresh(index=index)
    return succeeded
