from datetime import date
from typing import Protocol

from meal_planner.domain.models import MenuItem


class MenuRepository(Protocol):
    def list_available_menu(self) -> list[MenuItem]: ...


class MenuProvider(Protocol):
    def get_menu_for_dates(self, dates: list[date]) -> dict[date, list[MenuItem]]: ...
