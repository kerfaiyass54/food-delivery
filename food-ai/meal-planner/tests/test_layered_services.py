from datetime import date, time
from decimal import Decimal

from meal_planner.application.services.budget_allocator import BudgetAllocator
from meal_planner.application.services.preference_filter import filter_by_preferences
from meal_planner.domain.models import MenuItem
from meal_planner.domain.policies import is_restaurant_open


def item(
    product_id: int,
    name: str,
    product_type: str,
    price: str,
    *,
    speciality: str = "Italian",
    status: int = 2,
    operating_days: tuple[str, ...] = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"),
    off_days: tuple[str, ...] = (),
    opens: time | None = time(9, 0),
    closes: time | None = time(21, 0),
) -> MenuItem:
    return MenuItem(
        product_id=product_id,
        product_name=name,
        product_type=product_type,
        price=Decimal(price),
        stock=4,
        chef_id=product_id + 10,
        chef_name=f"Chef {product_id}",
        chef_speciality=speciality,
        restaurant_id=product_id + 20,
        restaurant_name=f"Restaurant {product_id}",
        restaurant_status=status,
        time_open=opens,
        time_close=closes,
        operating_days=operating_days,
        off_days=off_days,
    )


def test_restaurant_calendar_and_overnight_window():
    wednesday = date(2026, 12, 2)
    normal = item(1, "Pasta", "Main", "8")
    assert is_restaurant_open(normal, wednesday, time(12, 0))
    assert not is_restaurant_open(item(2, "Pasta", "Main", "8", status=1), wednesday, time(12, 0))
    assert not is_restaurant_open(item(3, "Pasta", "Main", "8", off_days=("Wednesday",)), wednesday, time(12, 0))

    late = item(
        4, "Noodles", "Main", "8",
        operating_days=("Tuesday",), opens=time(18, 0), closes=time(2, 0),
    )
    assert is_restaurant_open(late, wednesday, time(1, 0))
    assert not is_restaurant_open(late, wednesday, time(12, 0))


def test_preferences_rank_matching_menu_items_and_fall_back_if_no_match():
    soup = item(1, "Vegetable soup", "Soup", "6")
    pasta = item(2, "Tomato pasta", "Main", "8")
    filtered, no_match = filter_by_preferences([soup, pasta], ("tomato", "italian"))
    assert not no_match
    assert filtered[0].product_id == 2

    fallback, no_match = filter_by_preferences([soup], ("sushi",))
    assert no_match
    assert fallback == [soup]


def test_budget_allocator_respects_budget_and_never_repeats_a_product():
    day1, day2 = date(2026, 12, 2), date(2026, 12, 3)
    soup = item(1, "Soup", "Soup", "6")
    pasta = item(2, "Pasta", "Main", "7")
    meals, remaining = BudgetAllocator().allocate(
        {day1: [soup, pasta], day2: [soup, pasta]},
        Decimal("14.00"),
    )
    assert [meal.item.product_id for meal in meals] == [1, 2]
    assert remaining == Decimal("1.00")


def test_budget_allocator_skips_items_that_exceed_budget():
    day = date(2026, 12, 2)
    expensive = item(1, "Steak", "Main", "20")
    meals, remaining = BudgetAllocator().allocate({day: [expensive]}, Decimal("10"))
    assert meals == []
    assert remaining == Decimal("10")
