from unittest.mock import patch

from app.search_index import MAPPING, bulk_index, ensure_index


class FakeIndices:
    def __init__(self, exists=False):
        self._exists = exists
        self.created = None
        self.refreshed = None

    def exists(self, index):
        return self._exists

    def create(self, **kwargs):
        self.created = kwargs
        self._exists = True

    def refresh(self, index):
        self.refreshed = index


class FakeClient:
    def __init__(self, exists=False):
        self.indices = FakeIndices(exists)
        self.deleted = None

    def delete_by_query(self, **kwargs):
        self.deleted = kwargs


def test_ensure_index_creates_expected_mapping():
    client = FakeClient()

    ensure_index(client, "products-test")

    assert client.indices.created == {
        "index": "products-test",
        "mappings": MAPPING,
    }


def test_rebuild_clears_index_even_when_catalogue_is_empty():
    client = FakeClient()

    indexed = bulk_index([], client, "products-test")

    assert indexed == 0
    assert client.deleted["index"] == "products-test"
    assert client.deleted["query"] == {"match_all": {}}


def test_bulk_index_uses_product_id_as_stable_document_id():
    client = FakeClient()
    products = [{"product_id": 42, "product_name": "Soup"}]

    with patch("app.search_index.helpers.bulk", return_value=(1, [])) as bulk:
        indexed = bulk_index(products, client, "products-test")

    actions = list(bulk.call_args.args[1])
    assert indexed == 1
    assert actions == [{
        "_index": "products-test",
        "_id": "42",
        "_source": products[0],
    }]
    assert client.indices.refreshed == "products-test"


def test_bulk_index_raises_when_elasticsearch_reports_failures():
    client = FakeClient()

    with patch("app.search_index.helpers.bulk", return_value=(0, [{"error": "mapping"}])):
        try:
            bulk_index([{"product_id": 1}], client, "products-test")
        except RuntimeError as error:
            assert "failed to index" in str(error)
        else:
            raise AssertionError("Expected indexing failure to be raised")
