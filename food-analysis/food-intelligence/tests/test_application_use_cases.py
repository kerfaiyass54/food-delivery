from datetime import datetime, timezone
from decimal import Decimal

from food_intelligence.application.use_cases.rebuild_index import RebuildProductIndex
from food_intelligence.application.use_cases.query_analytics import QueryAnalytics
from food_intelligence.domain.models import ProductAnalytics


class FakeSource:
    def __init__(self, rows):
        self.rows = rows

    def list_product_analytics(self):
        return self.rows


class FakeSearch:
    def __init__(self):
        self.documents = None

    def rebuild(self, documents):
        self.documents = documents
        return len(documents)

    def overview(self):
        return {"products": 1}

    def top_products(self, limit):
        return [{"product_id": 1}][:limit]

    def by_type(self):
        return [{"key": "Main"}]

    def search(self, query, limit):
        return [{"product_name": query}][:limit]


def record() -> ProductAnalytics:
    return ProductAnalytics(
        product_id=7,
        product_name="Tomato pasta",
        product_type="Main",
        stock=4,
        price=Decimal("9.50"),
        cooked_at=datetime(2026, 12, 1, tzinfo=timezone.utc),
        chef_id=2,
        chef_name="Chef A",
        chef_speciality="Italian",
        restaurant_id=3,
        restaurant_name="Restaurant A",
        purchase_units=5,
        order_units=3,
        purchase_revenue=Decimal("40.00"),
        order_revenue=Decimal("28.50"),
        distinct_buyers=4,
        last_purchase_at=None,
    )


def test_rebuild_use_case_maps_domain_metrics_and_publishes_snapshot():
    destination = FakeSearch()
    result = RebuildProductIndex(FakeSource([record()]), destination).execute()

    document = destination.documents[0]
    assert result["indexed"] == 1
    assert document["product_id"] == 7
    assert document["total_units"] == 8
    assert document["total_revenue"] == 68.5
    assert document["freshness_age_hours"] >= 0


def test_rebuild_empty_catalogue_publishes_empty_snapshot():
    destination = FakeSearch()
    result = RebuildProductIndex(FakeSource([]), destination).execute()
    assert result["indexed"] == 0
    assert destination.documents == []


def test_query_use_case_delegates_to_search_port():
    repository = FakeSearch()
    queries = QueryAnalytics(repository)
    assert queries.overview() == {"products": 1}
    assert queries.top_products(1) == [{"product_id": 1}]
    assert queries.by_type() == [{"key": "Main"}]
    assert queries.search("pasta", 1) == [{"product_name": "pasta"}]
