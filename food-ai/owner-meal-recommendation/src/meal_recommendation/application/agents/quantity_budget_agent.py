from decimal import Decimal, ROUND_FLOOR
from typing import Any

from ...domain.ports import AgentRequestPort


class QuantityBudgetAgent:
    """Fetches trusted budget/catalogue data and allocates a portion-bounded basket."""
    def __init__(self, gateway: AgentRequestPort) -> None:
        self._gateway = gateway

    async def execute(self, command_id: int | None, context: dict[str, Any]) -> dict[str, Any]:
        source = await self._gateway.request(command_id, context)
        budget = Decimal(str(source.get("budget", "0")))
        remaining_budget = budget
        remaining_portions = int(context["peopleCount"])
        preferences = [value.casefold() for value in context.get("preferences", []) if value.strip()]
        products = source.get("availableProducts", [])

        def preference_score(product: dict[str, Any]) -> int:
            searchable = f"{product.get('productName', '')} {product.get('category', '')}".casefold()
            return sum(value in searchable for value in preferences)

        candidates = sorted(
            products,
            key=lambda product: (
                -preference_score(product),
                Decimal(str(product.get("unitPrice") or "0")),
                str(product.get("productName", "")).casefold(),
            ),
        )
        eligible = [
            product for product in candidates
            if int(product.get("stock") or 0) > 0
            and Decimal(str(product.get("unitPrice") or "0")) > 0
        ]
        plan: list[dict[str, Any]] = []

        for index, product in enumerate(eligible):
            if remaining_portions <= 0 or remaining_budget <= 0:
                break
            price = Decimal(str(product["unitPrice"]))
            stock = max(0, int(product.get("stock") or 0))
            affordable = int((remaining_budget / price).to_integral_value(rounding=ROUND_FLOOR))
            products_left = len(eligible) - index
            balanced_target = max(1, (remaining_portions + products_left - 1) // products_left)
            quantity = min(stock, remaining_portions, affordable, balanced_target)
            if quantity <= 0:
                continue

            line_total = (price * quantity).quantize(Decimal("0.01"))
            searchable = f"{product.get('productName', '')} {product.get('category', '')}".casefold()
            matches = [value for value in preferences if value in searchable]
            plan.append({
                "productId": product["productId"],
                "productName": product["productName"],
                "category": product.get("category"),
                "quantity": quantity,
                "unitPrice": float(price),
                "lineTotal": float(line_total),
                "matchedPreferences": matches,
            })
            remaining_budget -= line_total
            remaining_portions -= quantity

        return {
            "clientId": source.get("clientId"),
            "budget": float(budget),
            "currency": source.get("currency", "EUR"),
            "quantityPlan": plan,
            "requestedPortions": portions,
            "plannedPortions": sum(item["quantity"] for item in plan),
            "uncoveredPortions": remaining_portions,
            "estimatedTotal": float(budget - remaining_budget),
            "remainingBudget": float(remaining_budget),
            "allocationNote": "Portion-bounded, stock- and budget-constrained proposal ranked by keyword matches. Verify serving sizes, ingredients and allergen requirements before confirming.",
        }
