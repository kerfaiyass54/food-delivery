from decimal import Decimal, ROUND_FLOOR
from typing import Any
from ...domain.ports import AgentRequestPort

class QuantityBudgetAgent:
    """Fetches trusted budget/catalogue data and allocates stock-aware quantities."""
    def __init__(self, gateway: AgentRequestPort) -> None:
        self._gateway = gateway

    async def execute(self, command_id: int | None, context: dict[str, Any]) -> dict[str, Any]:
        source = await self._gateway.request(command_id, context)
        budget = Decimal(str(source.get("budget", "0")))
        remaining = budget
        portions = int(context["peopleCount"])
        preferences = [value.casefold() for value in context.get("preferences", []) if value.strip()]
        products = source.get("availableProducts", [])

        def ranking(product: dict[str, Any]) -> tuple[int, Decimal, str]:
            searchable = f"{product.get('productName', '')} {product.get('category', '')}".casefold()
            matches = sum(value in searchable for value in preferences)
            price = Decimal(str(product.get("unitPrice") or "0"))
            return (-matches, price, str(product.get("productName", "")).casefold())

        plan: list[dict[str, Any]] = []
        for product in sorted(products, key=ranking):
            price = Decimal(str(product.get("unitPrice") or "0"))
            stock = max(0, int(product.get("stock") or 0))
            if price <= 0 or stock <= 0 or remaining < price:
                continue
            quantity = min(stock, portions, int((remaining / price).to_integral_value(rounding=ROUND_FLOOR)))
            if quantity <= 0:
                continue
            line_total = (price * quantity).quantize(Decimal("0.01"))
            searchable = f"{product.get('productName', '')} {product.get('category', '')}".casefold()
            matched = [value for value in preferences if value in searchable]
            plan.append({
                "productId": product["productId"],
                "productName": product["productName"],
                "category": product.get("category"),
                "quantity": quantity,
                "unitPrice": float(price),
                "lineTotal": float(line_total),
                "matchedPreferences": matched,
            })
            remaining -= line_total

        return {
            "clientId": source.get("clientId"),
            "budget": float(budget),
            "currency": source.get("currency", "EUR"),
            "quantityPlan": plan,
            "estimatedTotal": float(budget - remaining),
            "remainingBudget": float(remaining),
            "allocationNote": "A stock- and budget-constrained proposal ranked by keyword matches. Verify portion sizes, ingredients and allergen requirements before confirming.",
        }
