from chef_recommendations.infrastructure.ml.foodcom_model import FoodComRecipeModel


class RecommendRecipes:
    def __init__(self, model: FoodComRecipeModel):
        self._model = model

    def execute(self, chef_speciality: str, limit: int = 10) -> list[dict]:
        if not 1 <= limit <= 30:
            raise ValueError("limit must be between 1 and 30")
        return self._model.recommend(chef_speciality, limit)
