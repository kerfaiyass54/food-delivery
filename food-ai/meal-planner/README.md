# Agentic Meal Planner

LangGraph orchestrates three focused nodes: restaurant/menu availability, general food-preference guidance, and budget selection. This initial implementation is deterministic and does not require an LLM key.

## Run

```powershell
cd food-ai/meal-planner
py -3.11 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -e ".[test]"
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8014
```

Set `DATABASE_URL` to a read-only PostgreSQL connection. Interactive API documentation is available at `http://localhost:8014/docs`.

## Preview request

```json
{
  "start_date": "2026-12-03",
  "days": 3,
  "budget_limit": 45.00,
  "preferred_terms": ["pasta", "Italian"]
}
```

POST the JSON to `/api/v1/meal-plans/preview`. The caller supplies the budget limit; this version does not read a client profile or access `Client.Weight`. The response is a preview only; it never creates orders.

## Tests

Run the database-independent tests:

```powershell
python -m pytest -q
python -m compileall -q app tests
```

GitHub Actions runs these checks when files in this service change. The tests mock the menu data source; they do not require a live PostgreSQL server.

## Agent responsibilities

1. **Restaurant/menu agent:** reads products, chef/restaurant relationships, stock, price, restaurant status, opening times, operating days, and off days.
2. **Food guidance agent:** applies the client's explicit text preferences and reports data limitations. It does not infer a diet, medical condition, calorie target, or weight goal.
3. **Budget agent:** selects in-stock menu items that fit the supplied budget and avoids repeating the same product in the preview.

## Important schema and safety limits

- `Client.Weight` is deliberately not queried or used. Weight alone cannot establish nutritional requirements, and this service does not provide weight-loss or medical advice.
- Product currently has no verified nutrition facts, ingredients, allergens, or serving size. The planner therefore cannot certify nutrition balance or allergen suitability; users must confirm ingredient/allergen details with the restaurant.
- A restaurant must have `Status=Open` and the target weekday in its operating-day list, with off days taking precedence. Overnight opening windows are associated with the weekday on which the restaurant opened.
- Product prices and stock are live catalogue values; a preview is not a reservation or stock guarantee.
- The supplied budget is used only as the preview spending cap. The API does not expose client profile details.

For production, add authenticated client ownership checks, a short-lived menu cache, structured preference fields, consent controls, plan persistence, and an explicit confirmation flow before any order is created.
