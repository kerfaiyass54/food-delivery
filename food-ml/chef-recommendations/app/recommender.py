from dataclasses import dataclass
from math import log1p
from threading import RLock
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass(frozen=True)
class RecommendationModel:
    products: list[dict[str, Any]]
    vectorizer: TfidfVectorizer
    matrix: Any


class ChefRecommender:
    def __init__(self) -> None:
        self._model: RecommendationModel | None = None
        self._lock = RLock()

    def train(self, products: list[dict[str, Any]]) -> int:
        texts = [
            " ".join(
                str(product.get(field) or "").strip()
                for field in ("product_name", "product_type", "chef_speciality")
            ).strip() or "catalogue item"
            for product in products
        ]
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=1,
            stop_words="english",
        )
        matrix = vectorizer.fit_transform(texts or ["empty catalogue"])
        model = RecommendationModel(list(products), vectorizer, matrix)
        with self._lock:
            self._model = model
        return len(products)

    def recommend(self, chef: dict[str, Any], limit: int = 8) -> list[dict[str, Any]]:
        if limit < 1:
            raise ValueError("limit must be at least 1")
        with self._lock:
            model = self._model
        if model is None:
            raise RuntimeError("Model has not been trained. Call POST /api/v1/model/retrain first.")

        query = model.vectorizer.transform([str(chef.get("chef_speciality") or "")])
        similarities = cosine_similarity(query, model.matrix).ravel()
        products = model.products
        max_demand = max(
            (
                self._integer(p.get("purchased_units")) + self._integer(p.get("ordered_units"))
                for p in products
            ),
            default=0,
        )
        candidates = []
        for index, product in enumerate(products):
            if product.get("chef_id") == chef.get("chef_id"):
                continue
            demand = self._integer(product.get("purchased_units")) + self._integer(
                product.get("ordered_units")
            )
            demand_score = log1p(demand) / log1p(max_demand) if max_demand else 0.0
            similarity = float(similarities[index])
            stock = self._integer(product.get("stock"))
            stock_score = 1.0 if stock > 0 else 0.0
            score = 0.55 * demand_score + 0.35 * similarity + 0.10 * stock_score
            candidates.append(
                {
                    "product_id": product["product_id"],
                    "suggested_product": product["product_name"],
                    "product_type": product["product_type"],
                    "reference_chef": product["chef_name"],
                    "reference_chef_speciality": product["chef_speciality"],
                    "price": str(product["price"]) if product.get("price") is not None else None,
                    "reference_stock": stock,
                    "observed_demand_units": demand,
                    "score": round(score, 4),
                    "reason": self._reason(similarity, demand, stock),
                }
            )
        return sorted(candidates, key=lambda item: item["score"], reverse=True)[:limit]

    @staticmethod
    def _integer(value: Any) -> int:
        return int(value or 0)

    @staticmethod
    def _reason(similarity: float, demand: int, stock: int) -> str:
        reasons = []
        if similarity >= 0.15:
            reasons.append("matches the chef speciality")
        if demand > 0:
            reasons.append(f"has {demand} observed purchase/order units")
        if stock > 0:
            reasons.append("currently has stock")
        return "; ".join(reasons) or (
            "catalogue candidate; collect more interactions before relying on this signal"
        )


recommender = ChefRecommender()
