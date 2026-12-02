# Agentic Client Meal Planner

## Goal
Generate a practical meal schedule by orchestrating three specialized agents. The system proposes meals from products currently offered by restaurants, checks opening/availability and prices, and evaluates the plan against the client's stated budget and preferences.

## Orchestration architecture
Use a central MealPlan Orchestrator (state machine / graph workflow) that calls three bounded agents and combines their structured outputs. Agents do not call each other directly.

1. Restaurant & Menu Agent
   - Reads Restaurant status, TimeOpen, TimeClose, OperatingDays and OffDays.
   - Reads Chef and Product catalogue; checks Product.Stock and Price.
   - Returns only restaurants open for the requested meal time and products with valid prices and available stock.
   - The current schema has no restaurant-to-product relationship, location coordinates, delivery radius, or per-product serving availability. Do not assume a Product belongs to a restaurant merely because its Chef has a RestaurantId; explicitly join through Chef.RestaurantId. Do not claim delivery-time availability unless added to the domain model.

2. Nutrition & Guidance Agent
   - Produces general, non-diagnostic meal-balance guidance from declared dietary preferences and available product metadata.
   - Current Client.Weight is not enough to infer nutritional needs, calorie targets, BMI, or medical advice. Do not generate weight-loss prescriptions or judge a client's body. Treat weight as optional and do not use it unless a qualified, reviewed policy establishes a legitimate purpose.
   - Current Product has no ingredients, allergens, calories, macros, or portion sizes. Until these are added and verified, return transparent limitations and general food-variety guidance rather than fabricated nutrition facts.
   - Support allergy/intolerance exclusions only after trusted ingredient/allergen metadata is available.

3. Budget & Planning Agent
   - Uses Client.Budget, city/currency context, user-selected planning period, and actual Product.Price values.
   - Builds a schedule that respects the total stated budget and shows per-item and total costs.
   - If prices are null, do not invent them; exclude those products or mark the plan incomplete.
   - Explain trade-offs and provide alternatives. Never place orders automatically.

4. MealPlan Orchestrator
   - Validates user request and consent.
   - Runs restaurant/menu discovery, then nutrition guidance and budget optimization (parallel where safe).
   - Resolves conflicts, checks all returned product/restaurant IDs against the source of truth, and returns a single plan with provenance.
   - Persist plans only after explicit user action; the initial endpoint is preview-only.

## Recommended technology
Python 3.11+, FastAPI, Pydantic, LangGraph for explicit stateful orchestration, and typed HTTP clients to the .NET API. Use deterministic tools for opening-hours, stock, price, and budget calculations. Use an LLM only for explanation and preference interpretation; it must not invent menu items, prices, opening status, or nutrition facts.

## API proposal
- `POST /api/v1/meal-plans/preview` — create a non-persisted proposed schedule.
- `GET /api/v1/meal-plans/{plan_id}` — retrieve a saved plan (after a later opt-in persistence feature).
- `GET /health`

Request should include requested dates/time windows, number of meals, budget cap, city, dietary preferences, exclusions, and optional cuisine preferences. Avoid collecting weight by default.

## Data contract changes to consider separately
- Product: ingredients, allergens, nutrition facts per serving, serving size, category, image, explicit availability.
- Restaurant/product relationship: explicit menu-item availability and serving stock rather than relying only on chef ownership.
- Restaurant: timezone and holiday/special-hours support.
- Client: currency, dietary preferences, allergen exclusions, consent and preference timestamps.
Any health-related fields require data minimization, access controls, retention limits, and a reviewed lawful purpose.

## Safety, privacy, and reliability
- Nutrition guidance is informational, not medical care.
- No diagnosis, treatment, calorie restriction, or weight-loss promises.
- Never infer sensitive health conditions from weight, nationality, or purchase history.
- Keep client data out of prompts unless required; redact logs and apply authorization per client.
- Tools are read-only for preview; require explicit confirmation before any future order or plan persistence.
- Add timeouts, retries, tool-call budgets, structured agent outputs, and deterministic fallback when an agent/LLM is unavailable.

## Acceptance criteria
- The three agents have separate typed input/output schemas and unit tests.
- Orchestrator validates restaurant opening schedule, product stock and price using source data.
- Budget calculations are deterministic and tested at boundary cases.
- Missing nutrition metadata is clearly disclosed rather than guessed.
- Preview never creates an order or changes stock.
- Each meal has traceable restaurant/product IDs, price, scheduled time, and explanation.
