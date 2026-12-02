from event_recommendation.application.ranking_service import EventRankingService
from event_recommendation.domain.models import EventCandidate

def test_fallback_ranker_returns_best_budget_fit_first(tmp_path):
    ranker = EventRankingService(str(tmp_path / "missing-model.joblib"))
    expensive = EventCandidate(1, "Expensive", "2026-12-20", "18:00", "Music", "desc",
                               50.0, 1, "R1", "Stuttgart", 100)
    affordable = EventCandidate(2, "Affordable", "2026-12-20", "18:00", "Food", "desc",
                                20.0, 2, "R2", "Stuttgart", 5)
    results = ranker.rank([expensive, affordable], 60.0, 5)
    assert results[0].event_id == 2
    assert len(results) == 2
