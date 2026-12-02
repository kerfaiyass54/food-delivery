from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class FoodComRecipeModel:
    """Sparse content model trained from Food.com recipe metadata."""

    def __init__(self) -> None:
        self._recipes: list[dict[str, Any]] = []
        self._vectorizer: TfidfVectorizer | None = None
        self._matrix = None

    def fit(self, recipes: list[dict[str, Any]]) -> int:
        vectorizer = TfidfVectorizer(
            max_features=120_000,
            ngram_range=(1, 2),
            min_df=2,
            max_df=0.98,
            sublinear_tf=True,
            stop_words="english",
            dtype=np.float32,
        )
        # Stream documents into sklearn instead of constructing a second full
        # list of joined recipe strings (the source corpus is hundreds of MB).
        documents = (
            " ".join(
                str(recipe.get(field) or "")
                for field in ("name", "description", "ingredients", "tags")
            )
            for recipe in recipes
        )
        if not recipes:
            self._recipes, self._vectorizer, self._matrix = [], None, None
            return 0
        matrix = vectorizer.fit_transform(documents).tocsr()
        # Keep only fields needed by inference; discard the bulky source text.
        self._recipes = [
            {
                "id": int(recipe["id"]),
                "name": recipe.get("name", ""),
                "minutes": recipe.get("minutes"),
                "average_rating": recipe.get("average_rating"),
                "rating_count": recipe.get("rating_count", 0),
            }
            for recipe in recipes
        ]
        self._vectorizer = vectorizer
        self._matrix = matrix
        return matrix.shape[0]

    def recommend(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        if not query.strip() or self._vectorizer is None or self._matrix is None:
            return []
        query_vector = self._vectorizer.transform([query])
        scores = cosine_similarity(query_vector, self._matrix).ravel()
        count = min(limit, scores.size)
        if count == 0:
            return []
        indices = np.argpartition(scores, -count)[-count:]
        indices = sorted(indices, key=lambda idx: (-float(scores[idx]), self._recipes[idx]["id"]))
        return [
            {
                "external_recipe_id": self._recipes[idx]["id"],
                "name": self._recipes[idx]["name"],
                "minutes": self._recipes[idx]["minutes"],
                "average_rating": self._recipes[idx]["average_rating"],
                "rating_count": self._recipes[idx]["rating_count"],
                "content_similarity": round(float(scores[idx]), 4),
                "source": "Food.com public recipe dataset",
            }
            for idx in indices
            if scores[idx] > 0
        ]

    def save(self, path: Path) -> None:
        if self._vectorizer is None or self._matrix is None:
            raise RuntimeError("Cannot persist an untrained Food.com model")
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(
            {"recipes": self._recipes, "vectorizer": self._vectorizer, "matrix": self._matrix},
            path,
            compress=3,
        )

    @classmethod
    def load(cls, path: Path) -> "FoodComRecipeModel":
        payload = joblib.load(path)
        model = cls()
        model._recipes = payload["recipes"]
        model._vectorizer = payload["vectorizer"]
        model._matrix = payload["matrix"]
        return model
