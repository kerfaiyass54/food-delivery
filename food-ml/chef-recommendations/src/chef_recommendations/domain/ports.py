from typing import Protocol

from chef_recommendations.domain.models import ChefProfile, ProductCandidate


class CatalogueRepository(Protocol):
    def list_recommendation_candidates(self) -> list[ProductCandidate]: ...
    def get_chef(self, chef_id: int) -> ChefProfile | None: ...


class RecipeDataset(Protocol):
    def load_recipes(self) -> list[dict]: ...
