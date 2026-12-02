from decimal import Decimal, ROUND_FLOOR
from typing import Any
from ...domain.ports import AgentRequestPort

class QuantityBudgetAgent:
    """Retrieves trusted budget/catalogue data and allocates stock-aware quantities."""
    def __init__(self, gateway: AgentRequestPort) -> None:
        self._gateway = gateway

    async def execute(self, command_id: int | None, context: dict[str, Any]) -> dict[str, Any]:
        source = await self._gateway.request(command_id, context)
        budget = Decimal(str(source.get("budget", "0")))
        remaining = budget
        portions = int(context["peopleCount"])
        products = source.get("availableProducts", [])
        ranked = sorted(
            products,
            key=lambda product: (
                Decimal(str(product.get("unitPrice") or "0")),
                str(product.get("productName", "")).casefold(),
            ),
        )
        plan: list[dict[str, Any]] = []
        for product in ranked:
            price = Decimal(str(product.get("unitPrice") or "0"))
            stock = max(0, int(product.get("stock") or 0))
            if price <= 0 or stock <= 0 or remaining < price:
                continue
            quantity = min(stock, portions, int((remaining / price).to_integral_value(rounding=ROUND_FLOOR)))
            if quantity <= 0:
                continue
            line_total = (price * quantity).quantize(Decimal("0.01"))
            plan.append({
                "productId": product["productId"],
                "productName": product["productName"],
                "category": product.get("category"),
                "quantity": quantity,
                "unitPrice": float(price),
                "lineTotal": float(line_total),
            })
            remaining -= line_total

        return {
            "clientId": source.get("clientId"),
            "budget": float(budget),
            "currency": source.get("currency", "EUR"),
            "quantityPlan": plan,
            "estimatedTotal": float(budget - remaining),
            "remainingBudget": float(remaining),
            "allocationNote": "Quantities are a stock- and budget-constrained starting proposal; verify portion sizes and dietary requirements before confirming.",
        }
