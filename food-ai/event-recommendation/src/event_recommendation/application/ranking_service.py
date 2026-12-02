from pathlib import Path
import joblib
from event_recommendation.application.feature_builder import EventFeatureBuilder
from event_recommendation.domain.models import EventCandidate, EventSuggestion

class EventRankingService:
    def __init__(self, model_path: str):
        self._model_path = Path(model_path)
        self._features = EventFeatureBuilder()
        self._model = joblib.load(self._model_path) if self._model_path.exists() else None
        self.model_version = getattr(self._model, "model_version_", "fallback-budget-popularity-v1")

    def rank(self, candidates: list[EventCandidate], budget: float, limit: int) -> list[EventSuggestion]:
        if not candidates:
            return []
        matrix = [self._features.build(candidate, budget) for candidate in candidates]
        if self._model is not None:
            scores = self._model.predict_proba(matrix)[:, 1]
        else:
            max_popularity = max((c.popularity for c in candidates), default=1) or 1
            scores = [
                0.75 * max(0.0, 1.0 - c.ticket_price / budget)
                + 0.25 * c.popularity / max_popularity
                for c in candidates
            ]
        ranked = sorted(zip(candidates, scores), key=lambda item: float(item[1]), reverse=True)
        return [
            EventSuggestion(
                event_id=c.event_id, event_name=c.event_name, event_date=c.event_date,
                event_hour=c.event_hour, theme=c.theme, restaurant_id=c.restaurant_id,
                restaurant_name=c.restaurant_name, restaurant_address=c.restaurant_address,
                ticket_price=c.ticket_price, score=round(float(score), 5),
                reason="Ranked by budget fit, event popularity and learned interaction patterns."
            )
            for c, score in ranked[:limit]
        ]
