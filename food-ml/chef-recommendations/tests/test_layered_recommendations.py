import csv
from decimal import Decimal
from pathlib import Path

from chef_recommendations.application.recommend_products import RecommendProducts
from chef_recommendations.domain.models import ChefProfile, ProductCandidate
from chef_recommendations.infrastructure.datasets.foodcom import load_foodcom_recipes
from chef_recommendations.infrastructure.ml.foodcom_model import FoodComRecipeModel
from chef_recommendations.infrastructure.ml.product_model import ProductContentModel


def candidate(product_id: int, chef_id: int, name: str, speciality: str, demand: int) -> ProductCandidate:
    return ProductCandidate(
        product_id=product_id,
        product_name=name,
        product_type="Main",
        price=Decimal("10.00"),
        stock=4,
        chef_id=chef_id,
        chef_name=f"Chef {chef_id}",
        chef_speciality=speciality,
        purchased_units=demand,
        ordered_units=0,
    )


def test_local_product_use_case_excludes_own_products_and_ranks_candidates():
    chef = ChefProfile(chef_id=1, name="A", speciality="Italian pasta")
    products = [
        candidate(10, 1, "Own pasta", "Italian", 100),
        candidate(11, 2, "Italian tomato pasta", "Italian cuisine", 20),
        candidate(12, 3, "Chocolate cake", "Pastry", 1),
    ]

    results = RecommendProducts().execute(chef, products, limit=10)

    assert [item.product_id for item in results] == [11, 12]
    assert results[0].score > results[1].score
    assert results[0].observed_demand == 20


def test_product_use_case_validates_limit():
    chef = ChefProfile(chef_id=1, name="A", speciality="Italian")
    try:
        RecommendProducts().execute(chef, [], limit=0)
        assert False, "Expected ValueError"
    except ValueError as error:
        assert "between 1 and 30" in str(error)


def test_foodcom_loader_aggregates_ratings_without_exposing_user_ids(tmp_path: Path):
    with (tmp_path / "RAW_recipes.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=["id", "name", "description", "ingredients", "tags", "minutes"],
        )
        writer.writeheader()
        writer.writerow({
            "id": 1,
            "name": "Tomato pasta",
            "description": "Italian meal",
            "ingredients": "['tomato', 'pasta']",
            "tags": "['italian']",
            "minutes": 20,
        })

    with (tmp_path / "RAW_interactions.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=["user_id", "recipe_id", "date", "rating", "review"],
        )
        writer.writeheader()
        writer.writerow({"user_id": 111, "recipe_id": 1, "date": "2018-01-01", "rating": 5, "review": "great"})
        writer.writerow({"user_id": 222, "recipe_id": 1, "date": "2018-01-02", "rating": 3, "review": "good"})

    recipes = load_foodcom_recipes(tmp_path)

    assert recipes[0]["average_rating"] == 4.0
    assert recipes[0]["rating_count"] == 2
    assert "user_id" not in recipes[0]
    assert "review" not in recipes[0]


def test_foodcom_model_fit_recommend_and_persist(tmp_path: Path):
    recipes = [
        {
            "id": 1, "name": "Italian tomato pasta", "description": "pasta dish",
            "ingredients": "tomato basil pasta", "tags": "italian dinner",
            "minutes": 20, "average_rating": 4.5, "rating_count": 10,
        },
        {
            "id": 2, "name": "Italian basil noodles", "description": "pasta meal",
            "ingredients": "basil noodles tomato", "tags": "italian lunch",
            "minutes": 25, "average_rating": 4.0, "rating_count": 5,
        },
        {
            "id": 3, "name": "Chocolate cake", "description": "sweet dessert",
            "ingredients": "cocoa flour sugar", "tags": "dessert baking",
            "minutes": 50, "average_rating": 4.8, "rating_count": 20,
        },
    ]
    model = FoodComRecipeModel()
    assert model.fit(recipes) == 3
    assert model.recommend("Italian tomato pasta", limit=2)[0]["external_recipe_id"] == 1

    artifact = tmp_path / "foodcom.joblib"
    model.save(artifact)
    restored = FoodComRecipeModel.load(artifact)
    assert restored.recommend("Italian tomato pasta", limit=2)[0]["external_recipe_id"] == 1



def test_local_product_content_model_uses_sparse_similarity_and_reuses_catalogue():
    products = [
        candidate(1, 10, "Tomato basil pasta", "Italian cuisine", 5),
        candidate(2, 20, "Chocolate cake", "Pastry", 3),
    ]
    model = ProductContentModel()
    assert model.fit_if_changed(products) is True
    scores = model.similarities("Italian pasta")
    assert len(scores) == 2
    assert scores[0] > scores[1]
    assert model.fit_if_changed(products) is False
