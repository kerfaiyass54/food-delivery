from datetime import date
from threading import RLock
from time import monotonic

from meal_planner.domain.models import MenuItem
from meal_planner.domain.ports import MenuRepository
from meal_planner.domain.policies import is_restaurant_open


class CachedMenuProvider:
    """Caches one catalogue snapshot, then filters it in memory for all requested dates."""

    def __init__(self, repository: MenuRepository, ttl_seconds: int = 30):
        self._repository = repository
        self._ttl = ttl_seconds
        self._lock = RLock()
        self._snapshot: list[MenuItem] | None = None
        self._expires_at = 0.0

    def _get_snapshot(self) -> list[MenuItem]:
        with self._lock:
            if self._snapshot is None or monotonic() >= self._expires_at:
                self._snapshot = self._repository.list_available_menu()
                self._expires_at = monotonic() + self._ttl
            return list(self._snapshot)

    def invalidate(self) -> None:
        with self._lock:
            self._snapshot = None
            self._expires_at = 0.0

    def get_menu_for_dates(
        self,
        dates: list[date],
        requested_time=None,
    ) -> dict[date, list[MenuItem]]:
        snapshot = self._get_snapshot()
        return {
            target_date: [
                item for item in snapshot
                if is_restaurant_open(item, target_date, requested_time)
            ]
            for target_date in dates
        }
