from datetime import date
from decimal import Decimal

from meal_planner.domain.models import MenuItem, PlannedMeal


class BudgetAllocator:
    """Greedy bounded planner: one unique product per day, with variety and price tie-breaks."""

    def allocate(
        self,
        menus_by_date: dict[date, list[MenuItem]],
        budget_limit: Decimal,
    ) -> tuple[list[PlannedMeal], Decimal]:
        remaining = Decimal(budget_limit)
        selected: list[PlannedMeal] = []
        used_products: set[int] = set()
        used_types: set[str] = set()

        for target_date in sorted(menus_by_date):
            best: MenuItem | None = None
            best_key = None
            for item in menus_by_date[target_date]:
                if item.product_id in used_products or item.price > remaining or item.stock <= 0:
                    continue
                key = (item.product_type in used_types, item.price, item.product_id)
                if best_key is None or key < best_key:
                    best, best_key = item, key
            if best is None:
                continue

            remaining -= best.price
            used_products.add(best.product_id)
            used_types.add(best.product_type)
            selected.append(
                PlannedMeal(
                    date=target_date,
                    item=best,
                    reason="In stock, available on the selected date, and within the remaining budget.",
                )
            )
        return selected, remaining
