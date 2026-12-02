from math import log1p

from chef_recommendations.domain.models import ChefProfile, ProductCandidate, Recommendation


class RecommendProducts:
    """Rank local catalogue candidates; never interpret scores as probabilities."""

    def execute(
        self,
        chef: ChefProfile,
        candidates: list[ProductCandidate],
        limit: int = 8,
    ) -> list[Recommendation]:
        if not 1 <= limit <= 30:
            raise ValueError("limit must be between 1 and 30")

        eligible = [item for item in candidates if item.chef_id != chef.chef_id]
        max_demand = max((item.observed_demand for item in eligible), default=0)
        ranked: list[Recommendation] = []

        for item in eligible:
            demand_score = (
                log1p(item.observed_demand) / log1p(max_demand) if max_demand else 0.0
            )
            text = f"{item.product_name} {item.product_type} {item.chef_speciality}".casefold()
            terms = [term for term in chef.speciality.casefold().split() if len(term) > 2]
            overlap = sum(term in text for term in terms) / max(1, len(terms))
            stock_score = 1.0 if item.stock > 0 else 0.0
            score = 0.55 * demand_score + 0.35 * overlap + 0.10 * stock_score

            reasons = []
            if overlap:
                reasons.append("matches speciality terms")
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
