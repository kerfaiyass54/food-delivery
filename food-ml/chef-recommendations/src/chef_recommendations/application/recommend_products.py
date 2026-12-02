from math import log1p

from chef_recommendations.domain.models import ChefProfile, ProductCandidate, Recommendation


class RecommendProducts:
    """Combine content similarity with local observed demand and current stock."""

    def execute(
        self,
        chef: ChefProfile,
        candidates: list[ProductCandidate],
        limit: int = 8,
        similarities: list[float] | None = None,
    ) -> list[Recommendation]:
        if not 1 <= limit <= 30:
            raise ValueError("limit must be between 1 and 30")
        if similarities is not None and len(similarities) != len(candidates):
            raise ValueError("similarity scores must align with the candidate catalogue")

        eligible = [item for item in candidates if item.chef_id != chef.chef_id]
        max_demand = max((item.observed_demand for item in eligible), default=0)
        ranked: list[Recommendation] = []
        for index, item in enumerate(candidates):
            if item.chef_id == chef.chef_id:
                continue
            similarity = max(0.0, float(similarities[index])) if similarities is not None else 0.0
            demand_score = (
                log1p(item.observed_demand) / log1p(max_demand) if max_demand else 0.0
            )
            stock_score = 1.0 if item.stock > 0 else 0.0
            score = 0.45 * similarity + 0.45 * demand_score + 0.10 * stock_score

            reasons = []
            if similarity >= 0.10:
                reasons.append("content matches the chef speciality")
            if item.observed_demand:
                reasons.append(f"{item.observed_demand} observed purchase/order units")
            if item.stock > 0:
                reasons.append("currently listed in stock")
            ranked.append(
                Recommendation(
                    product_id=item.product_id,
                    product_name=item.product_name,
                    product_type=item.product_type,
                    price=item.price,
                    reference_chef=item.chef_name,
                    observed_demand=item.observed_demand,
                    available_stock=item.stock,
                    score=round(score, 4),
                    reasons=tuple(reasons),
                )
            )
        return sorted(ranked, key=lambda value: (-value.score, value.product_id))[:limit]
