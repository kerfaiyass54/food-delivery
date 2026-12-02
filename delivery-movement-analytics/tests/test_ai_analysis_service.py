from datetime import datetime, timedelta, timezone

from app.services.ai_analysis_service import analyse_patterns


def test_ai_analysis_explains_when_history_is_too_small():
    start = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
    points = [
        {"captured_at": start, "accuracy_m": 8.0},
        {"captured_at": start + timedelta(seconds=10), "accuracy_m": 8.0},
    ]
    anomalies, insights = analyse_patterns(points, [], {"point_count": 2, "idle_duration_minutes": 0})

    assert anomalies == []
    assert insights[0]["kind"] == "data_quality"
