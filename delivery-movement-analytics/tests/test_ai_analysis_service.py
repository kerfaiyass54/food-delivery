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



def test_ai_model_compares_route_segments_across_history():
    from app.services.ai_analysis_service import analyse_segment_samples

    samples = [
        {
            "captured_at": f"2026-12-01T10:{index:02d}:00+00:00",
            "speed_kmh": 18.0 + (index % 2),
            "distance_m": 50.0,
            "duration_seconds": 10.0,
            "accuracy_m": 8.0,
            "session_id": f"session-{index // 4}",
        }
        for index in range(12)
    ]
    samples[-1]["speed_kmh"] = 180.0
    samples[-1]["distance_m"] = 500.0

    anomalies, insights = analyse_segment_samples(
        samples,
        {"point_count": 13, "idle_duration_minutes": 0.0},
    )

    assert insights[0]["kind"] == "ml_pattern_scan"
    assert anomalies
    assert all("session_id" in anomaly for anomaly in anomalies)
