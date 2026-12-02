import pytest

from app.recommender import ChefRecommender


def product(
    product_id: int,
    chef_id: int,
    name: str,
    speciality: str,
    *,
    product_type: str = "Main course",
    purchased: int = 0,
    ordered: int = 0,
    stock: int = 1,
) -> dict:
    return {
        "product_id": product_id,
        "product_name": name,
        "product_type": product_type,
        "price": 12.5,
        "stock": stock,
        "chef_id": chef_id,
        "chef_name": f"Chef {chef_id}",
        "chef_speciality": speciality,
        "purchased_units": purchased,
        "ordered_units": ordered,
    }


def test_recommendations_exclude_requesting_chefs_own_products_and_rank_relevant_items():
    recommender = ChefRecommender()
    recommender.train(
        [
            product(1, 10, "Spicy chicken pasta", "Italian cuisine", purchased=20),
            product(2, 20, "Tomato basil pasta", "Italian cuisine", purchased=8, ordered=4),
            product(3, 30, "Chocolate cake", "Pastry", purchased=1),
        ]
    )

    results = recommender.recommend(
        {"chef_id": 10, "chef_speciality": "Italian cuisine"},
        limit=5,
    )

    assert [item["product_id"] for item in results] == [2, 3]
    assert results[0]["observed_demand_units"] == 12
    assert "matches the chef speciality" in results[0]["reason"]


def test_recommendations_respect_limit_and_include_explainability_fields():
    recommender = ChefRecommender()
    recommender.train(
        [
            product(1, 1, "Vegetable soup", "Healthy meals", purchased=4),
            product(2, 2, "Lentil soup", "Healthy meals", purchased=2),
            product(3, 3, "Apple tart", "Desserts", purchased=1),
        ]
    )

    results = recommender.recommend({"chef_id": 99, "chef_speciality": "Healthy meals"}, limit=1)

    assert len(results) == 1
    assert {"score", "reason", "observed_demand_units", "reference_stock"} <= results[0].keys()


def test_recommend_before_training_raises_clear_error():
    with pytest.raises(RuntimeError, match="Model has not been trained"):
        ChefRecommender().recommend({"chef_id": 1, "chef_speciality": "Italian"})


def test_empty_catalogue_trains_and_returns_no_recommendations():
    recommender = ChefRecommender()

    assert recommender.train([]) == 0
    assert recommender.recommend({"chef_id": 1, "chef_speciality": "Italian"}) == []


def test_blank_product_text_and_null_metrics_do_not_break_training():
    recommender = ChefRecommender()
    recommender.train(
        [
            {
                **product(1, 1, "", ""),
                "product_type": "",
                "chef_speciality": "",
                "purchased_units": None,
                "ordered_units": None,
                "stock": None,
            }
        ]
    )

    assert recommender.recommend({"chef_id": 2, "chef_speciality": ""})[0][
        "observed_demand_units"
    ] == 0


def test_invalid_limit_is_rejected():
    recommender = ChefRecommender()
    recommender.train([])

    with pytest.raises(ValueError, match="limit must be at least 1"):
        recommender.recommend({"chef_id": 1}, limit=0)
