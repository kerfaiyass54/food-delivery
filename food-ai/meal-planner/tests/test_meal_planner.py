from datetime import date, time
from decimal import Decimal

from app.agents import budget_agent, food_guidance_agent, restaurant_menu_agent
from app.catalog import is_restaurant_open
from app.schemas import MealPlanRequest
from app.workflow import meal_plan_workflow


def menu_item(
    product_id: int,
    name: str,
    product_type: str,
    price: str,
    *,
    status: int = 2,
    operating_days: list[str] | None = None,
    off_days: list[str] | None = None,
    time_open: time | None = time(9, 0),
    time_close: time | None = time(21, 0),
) -> dict:
    return {
        "product_id": product_id,
        "product_name": name,
        "product_type": product_type,
        "price": Decimal(price),
        "stock": 5,
        "chef_id": product_id + 100,
        "chef_name": f"Chef {product_id}",
        "chef_speciality": "Italian cuisine",
        "restaurant_id": product_id + 200,
        "restaurant_name": f"Restaurant {product_id}",
        "restaurant_status": status,
        "time_open": time_open,
        "time_close": time_close,
        "operating_days": operating_days or [
            "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
        ],
        "off_days": off_days or [],
    }


def test_restaurant_open_checks_status_operating_days_and_off_days():
    day = date(2026, 12, 2)  # Wednesday
    item = menu_item(1, "Pasta", "Main", "8.00", operating_days=["Wednesday"])

    assert is_restaurant_open(item, day, time(12, 0)) is True
    assert is_restaurant_open({**item, "restaurant_status": 1}, day, time(12, 0)) is False
    assert is_restaurant_open({**item, "off_days": ["Wednesday"]}, day, time(12, 0)) is False
    assert is_restaurant_open(item, day, time(22, 0)) is False


def test_overnight_hours_use_the_day_the_restaurant_opened():
    tuesday = date(2026, 12, 1)
    item = menu_item(
        1,
        "Late-night noodles",
        "Main",
        "9.00",
        operating_days=["Monday"],
        time_open=time(18, 0),
        time_close=time(2, 0),
    )

    assert is_restaurant_open(item, tuesday, time(1, 0)) is True
    assert is_restaurant_open({**item, "off_days": ["Monday"]}, tuesday, time(1, 0)) is False
    assert is_restaurant_open(item, tuesday, time(12, 0)) is False


def test_restaurant_menu_agent_builds_date_specific_menus(monkeypatch):
    products = [
        menu_item(1, "Wednesday pasta", "Main", "8.00", operating_days=["Wednesday"]),
        menu_item(2, "Closed restaurant dish", "Main", "8.00", status=1),
    ]
    monkeypatch.setattr("app.agents.load_menu", lambda: products)
    request = MealPlanRequest(start_date=date(2026, 12, 2), days=2, budget_limit=Decimal("20"))

    result = restaurant_menu_agent({"request": request, "notes": []})

    assert [item["product_id"] for item in result["menus_by_date"][date(2026, 12, 2)]] == [1]
    assert result["menus_by_date"][date(2026, 12, 3)] == []


def test_food_guidance_filters_matching_preferences_and_falls_back_when_no_match():
    request = MealPlanRequest(
        start_date=date(2026, 12, 2),
        days=1,
        budget_limit=Decimal("20"),
        preferred_terms=["vegan"],
    )
    day = date(2026, 12, 2)
    pasta = menu_item(1, "Pasta", "Main", "8.00")
    vegan_soup = menu_item(2, "Vegan soup", "Soup", "6.00")

    matched = food_guidance_agent(
        {"request": request, "menus_by_date": {day: [pasta, vegan_soup]}, "notes": []}
    )
    assert [item["product_id"] for item in matched["menus_by_date"][day]] == [2]

    fallback = food_guidance_agent(
        {"request": request, "menus_by_date": {day: [pasta]}, "notes": []}
    )
    assert fallback["menus_by_date"][day] == [pasta]
    assert any("broader menu retained" in note for note in fallback["notes"])


def test_budget_agent_respects_cap_and_avoids_repeating_products():
    request = MealPlanRequest(
        start_date=date(2026, 12, 2),
        days=2,
        budget_limit=Decimal("14.00"),
    )
    first_day = date(2026, 12, 2)
    second_day = date(2026, 12, 3)
    soup = menu_item(1, "Vegetable soup", "Soup", "6.00")
    pasta = menu_item(2, "Tomato pasta", "Main", "7.00")

    result = budget_agent(
        {
            "request": request,
            "menus_by_date": {first_day: [soup, pasta], second_day: [soup, pasta]},
            "notes": [],
        }
    )

    assert [meal["product_id"] for meal in result["meals"]] == [1, 2]
    assert result["estimated_total"] == Decimal("13.00")
    assert result["remaining_budget"] == Decimal("1.00")
    assert len({meal["product_id"] for meal in result["meals"]}) == 2


def test_budget_agent_reports_unfilled_days_when_budget_is_too_small():
    request = MealPlanRequest(
        start_date=date(2026, 12, 2),
        days=2,
        budget_limit=Decimal("5.00"),
    )
    item = menu_item(1, "Pasta", "Main", "8.00")

    result = budget_agent(
        {
            "request": request,
            "menus_by_date": {
                date(2026, 12, 2): [item],
                date(2026, 12, 3): [item],
            },
            "notes": [],
        }
    )

    assert result["meals"] == []
    assert result["estimated_total"] == Decimal("0.00")
    assert any("Only 0 of 2 requested days" in note for note in result["notes"])


def test_langgraph_workflow_returns_a_budgeted_preview(monkeypatch):
    products = [
        menu_item(1, "Vegetable soup", "Soup", "6.00"),
        menu_item(2, "Tomato pasta", "Main", "7.00"),
    ]
    monkeypatch.setattr("app.agents.load_menu", lambda: products)
    request = MealPlanRequest(
        start_date=date(2026, 12, 2),
        days=2,
        budget_limit=Decimal("14.00"),
        preferred_terms=["Italian"],
    )

    result = meal_plan_workflow.invoke({"request": request, "notes": []})

    assert result["estimated_total"] <= request.budget_limit
    assert len(result["meals"]) == 2
    assert result["remaining_budget"] == Decimal("1.00")
