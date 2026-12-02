from elasticsearch import AsyncElasticsearch

from app.core.config import settings

client: AsyncElasticsearch | None = None


async def connect_elasticsearch() -> AsyncElasticsearch:
    global client
    kwargs: dict = {"hosts": [settings.elasticsearch_url], "request_timeout": 10}
    if settings.elasticsearch_username and settings.elasticsearch_password:
        kwargs["basic_auth"] = (settings.elasticsearch_username, settings.elasticsearch_password)
    client = AsyncElasticsearch(**kwargs)
    await client.ping()
    await ensure_indices(client)
    return client


async def ensure_indices(es: AsyncElasticsearch) -> None:
    indices = {
        settings.elasticsearch_events_index: {
            "properties": {
                "location": {"type": "geo_point"},
                "delivery_man_id": {"type": "integer"},
                "delivery_id": {"type": "integer"},
                "session_id": {"type": "keyword"},
                "captured_at": {"type": "date"},
                "accuracy_m": {"type": "float"},
                "speed_mps": {"type": "float"},
                "heading_deg": {"type": "float"},
            }
        },
        settings.elasticsearch_analyses_index: {
            "properties": {
                "delivery_man_id": {"type": "integer"},
                "created_at": {"type": "date"},
                "period_start": {"type": "date"},
                "period_end": {"type": "date"},
                "route": {"type": "geo_shape"},
                "metrics": {"type": "object", "enabled": True},
                "anomalies": {"type": "nested"},
            }
        },
    }
    for name, mapping in indices.items():
        if not await es.indices.exists(index=name):
            await es.indices.create(index=name, mappings=mapping)


def get_elasticsearch() -> AsyncElasticsearch:
    if client is None:
        raise RuntimeError("Elasticsearch client has not been initialized")
    return client


async def close_elasticsearch() -> None:
    global client
    if client is not None:
        await client.close()
        client = None
