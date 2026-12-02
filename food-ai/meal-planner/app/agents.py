from datetime import timedelta
from decimal import Decimal
from typing import Any

from app.catalog import is_restaurant_open, load_client_budget, load_menu
from app.schemas import MealPlanRequest


def restaurant_menu_agent(state: dict[str, Any]) -> dict[str, Any]:
    request: MealPlanRequest = state["request"]
    catalog = load_menu()
    menus_by_date = {}
    for offset in range(request.days):
        target_date = request.start_date + timedelta(days=offset)
        menus_by_date[target_date] = [
            item for item in catalog
            if is_restaurant_open(item, target_date, request.requested_time)
        ]
    return {"menus_by_date": menus_by_date, "notes": list(state.get("notes", []))}


def food_guidance_agent(state: dict[str, Any]) -> dict[str, Any]:
    request: MealPlanRequest = state["request"]
    menus = {day: list(items) for day, items in state["menus_by_date"].items()}
    terms = [term.casefold().strip() for term in request.preferred_terms if term.strip()]
    notes = list(state.get("notes", []))
    if terms:
        for target_date, products in menus.items():
            matching = [
                product for product in products
                if any(term in " ".join([
                    str(product["product_name"]),
                    str(product["product_type"]),
                    str(product["chef_speciality"]),
                ]).casefold() for term in terms)
            ]
            if matching:
                menus[target_date] = matching
            else:
                notes.append(f"No menu match for preferences on {target_date}; broader menu retained.")
    notes.append(
        "Food guidance is limited to menu variety and stated preferences. The catalogue has no verified "
        "nutrition, ingredient, or allergen data, so no medical or nutrition claims are made."
    )
    return {"menus_by_date": menus, "notes": notes}


def budget_agent(state: dict[str, Any]) -> dict[str, Any]:
    request: MealPlanRequest = state["request"]
    if request.budget_limit is not None:
        budget = request.budget_limit
    else:
        budget = load_client_budget(request.client_id)
        if budget is None:
            raise ValueError("Client not found or no budget is available.")
    remaining = Decimal(budget)
    selected = []
    used_products: set[int] = set()
    used_types: set[str] = set()
    notes = list(state.get("notes", []))

    for target_date, products in sorted(state["menus_by_date"].items()):
        # Prefer an unused product type, then the least expensive item that fits.
        candidates = sorted(
            products,
            key=lambda item: (
                str(item["product_type"]) in used_types,
                Decimal(item["price"]),
            ),
        )
        chosen = next(
            (
                item for item in candidates
                if item["product_id"] not in used_products and Decimal(item["price"]) <= remaining
            ),
            None,
        )
        if chosen is None:
            continue
        price = Decimal(chosen["price"])
        remaining -= price
        used_products.add(chosen["product_id"])
        used_types.add(str(chosen["product_type"]))
        selected.append({
            "date": target_date,
            "product_id": chosen["product_id"],
            "product_name": chosen["product_name"],
            "product_type": chosen["product_type"],
            "price": price,
            "restaurant_id": chosen["restaurant_id"],
            "restaurant_name": chosen["restaurant_name"],
            "chef_id": chosen["chef_id"],
            "chef_name": chosen["chef_name"],
            "reason": "In stock, available on the selected date, and within the remaining budget.",
        })

    if len(selected) < request.days:
        notes.append(
            f"Only {len(selected)} of {request.days} requested days could be filled within the budget "
            "and current menu availability."
        )
    return {
        "budget_limit": Decimal(budget),
        "estimated_total": Decimal(budget) - remaining,
        "remaining_budget": remaining,
        "meals": selected,
        "notes": notes,
    }
