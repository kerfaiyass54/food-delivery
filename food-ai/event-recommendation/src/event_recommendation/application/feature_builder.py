from event_recommendation.domain.models import EventCandidate

class EventFeatureBuilder:
    FEATURE_NAMES = ("budget_fit", "popularity", "theme_length", "description_length", "price_ratio")

    def build(self, candidate: EventCandidate, budget: float) -> list[float]:
        ratio = candidate.ticket_price / budget
        return [
            max(0.0, 1.0 - ratio),
            float(candidate.popularity),
            float(min(len(candidate.theme), 100)),
            float(min(len(candidate.description), 500)),
            ratio,
        ]
