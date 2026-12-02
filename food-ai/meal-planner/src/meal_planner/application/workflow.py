from datetime import timedelta
from typing import TypedDict

from langgraph.graph import END, StateGraph

from meal_planner.application.services.budget_allocator import BudgetAllocator
from meal_planner.application.services.preference_filter import filter_by_preferences
from meal_planner.domain.models import MealPlanCriteria, PlannedMeal
from meal_planner.domain.ports import MenuProvider


class MealPlanState(TypedDict, total=False):
    request: MealPlanCriteria
    menus_by_date: dict
    notes: list[str]
    meals: list[PlannedMeal]
    estimated_total: object
    remaining_budget: object


def build_workflow(menu_provider: MenuProvider):
    allocator = BudgetAllocator()

    def restaurant_menu_agent(state: MealPlanState) -> dict:
        request = state["request"]
        dates = [request.start_date + timedelta(days=offset) for offset in range(request.days)]
        menus = menu_provider.get_menu_for_dates(dates, request.requested_time)
        return {"menus_by_date": menus, "notes": list(state.get("notes", []))}

    def food_guidance_agent(state: MealPlanState) -> dict:
        request = state["request"]
        menus = {}
        notes = list(state.get("notes", []))
        for target_date, items in state["menus_by_date"].items():
            filtered, no_match = filter_by_preferences(items, request.preferred_terms)
            menus[target_date] = filtered
            if no_match:
                notes.append(
                    f"No preference match on {target_date}; the available menu was retained."
                )
        notes.append(
            "Guidance uses menu text only. Ingredient, allergen and nutrition data are not verified."
        )
        return {"menus_by_date": menus, "notes": notes}

    def budget_agent(state: MealPlanState) -> dict:
        request = state["request"]
        meals, remaining = allocator.allocate(state["menus_by_date"], request.budget_limit)
        total = request.budget_limit - remaining
        notes = list(state.get("notes", []))
        if len(meals) < request.days:
            notes.append(
                f"Only {len(meals)} of {request.days} requested days fit the current menu and budget."
            )
        return {
            "meals": meals,
            "estimated_total": total,
            "remaining_budget": remaining,
            "notes": notes,
        }

    graph = StateGraph(MealPlanState)
    graph.add_node("restaurant_menu_agent", restaurant_menu_agent)
    graph.add_node("food_guidance_agent", food_guidance_agent)
    graph.add_node("budget_agent", budget_agent)
    graph.set_entry_point("restaurant_menu_agent")
    graph.add_edge("restaurant_menu_agent", "food_guidance_agent")
    graph.add_edge("food_guidance_agent", "budget_agent")
    graph.add_edge("budget_agent", END)
    return graph.compile()
