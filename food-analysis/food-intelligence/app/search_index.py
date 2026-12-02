"""Backward-compatible adapter for the original app.search_index import.

New application code uses food_intelligence.infrastructure.elasticsearch.repository.
"""

from elasticsearch import helpers

from food_intelligence.infrastructure.elasticsearch.repository import MAPPING


def ensure_index(client, index: str) -> None:
    if not client.indices.exists(index=index):
        client.indices.create(index=index, mappings=MAPPING)


def bulk_index(documents: list[dict], client, index: str) -> int:
    ensure_index(client, index)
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
