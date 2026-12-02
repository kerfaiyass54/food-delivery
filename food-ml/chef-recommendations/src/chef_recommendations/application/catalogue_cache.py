from threading import RLock
from time import monotonic

from chef_recommendations.domain.models import ProductCandidate
from chef_recommendations.infrastructure.postgres.repository import PostgresCatalogueRepository


class CatalogueCache:
    """Small process-local TTL cache; explicit invalidation follows model retraining."""

    def __init__(self, repository: PostgresCatalogueRepository, ttl_seconds: int = 60):
        self._repository = repository
        self._ttl = ttl_seconds
        self._lock = RLock()
        self._items: list[ProductCandidate] | None = None
        self._expires_at = 0.0

    def list_candidates(self, force_refresh: bool = False) -> list[ProductCandidate]:
        with self._lock:
            if force_refresh or self._items is None or monotonic() >= self._expires_at:
                self._items = self._repository.list_recommendation_candidates()
                self._expires_at = monotonic() + self._ttl
            return list(self._items)

    def invalidate(self) -> None:
        with self._lock:
            self._items = None
            self._expires_at = 0.0
