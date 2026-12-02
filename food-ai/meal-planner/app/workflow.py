from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from app.agents import budget_agent, food_guidance_agent, restaurant_menu_agent
from app.schemas import MealPlanRequest


class MealPlanState(TypedDict, total=False):
    request: MealPlanRequest
    menus_by_date: dict
    notes: list[str]
    budget_limit: Any
    estimated_total: Any
    remaining_budget: Any
    meals: list[dict]


def build_workflow():
    graph = StateGraph(MealPlanState)
    graph.add_node("restaurant_menu_agent", restaurant_menu_agent)
    graph.add_node("food_guidance_agent", food_guidance_agent)
    graph.add_node("budget_agent", budget_agent)
    graph.set_entry_point("restaurant_menu_agent")
    graph.add_edge("restaurant_menu_agent", "food_guidance_agent")
    graph.add_edge("food_guidance_agent", "budget_agent")
    graph.add_edge("budget_agent", END)
    return graph.compile()


meal_plan_workflow = build_workflow()
