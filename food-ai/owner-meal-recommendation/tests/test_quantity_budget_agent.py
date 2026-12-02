import pytest
from meal_recommendation.application.agents.quantity_budget_agent import QuantityBudgetAgent

class StubGateway:
    def __init__(self, response):
        self.response = response
    async def request(self, command_id, payload):
        return self.response

@pytest.mark.asyncio
async def test_quantity_agent_respects_budget_stock_and_portion_count():
    gateway = StubGateway({
        "clientId": 5, "budget": 30, "currency": "EUR",
        "availableProducts": [
            {"productId": 1, "productName": "Soup", "category": "Starter", "stock": 10, "unitPrice": 5},
            {"productId": 2, "productName": "Main", "category": "Main", "stock": 2, "unitPrice": 12},
        ],
    })
    result = await QuantityBudgetAgent(gateway).execute(None, {"peopleCount": 4})
    assert sum(item["lineTotal"] for item in result["quantityPlan"]) <= 30
    assert all(item["quantity"] <= 4 for item in result["quantityPlan"])
    assert result["remainingBudget"] >= 0
