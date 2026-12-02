from food_intelligence.domain.ports import SearchAnalyticsRepository


class QueryAnalytics:
    def __init__(self, repository: SearchAnalyticsRepository):
        self._repository = repository

    def overview(self) -> dict:
        return self._repository.overview()

    def top_products(self, limit: int) -> list[dict]:
        return self._repository.top_products(limit)

    def by_type(self) -> list[dict]:
        return self._repository.by_type()

    def search(self, query: str, limit: int) -> list[dict]:
        return self._repository.search(query, limit)
