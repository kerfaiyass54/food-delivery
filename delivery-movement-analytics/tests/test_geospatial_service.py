from datetime import datetime, timedelta, timezone

from app.services.geospatial_service import calculate_route


def test_calculate_route_returns_distance_and_geojson():
    start = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
    points = [
        {"captured_at": start, "latitude": 48.1371, "longitude": 11.5754, "accuracy_m": 8.0},
        {"captured_at": start + timedelta(minutes=2), "latitude": 48.1380, "longitude": 11.5765, "accuracy_m": 7.0},
        {"captured_at": start + timedelta(minutes=4), "latitude": 48.1390, "longitude": 11.5780, "accuracy_m": 6.0},
    ]

    metrics, route = calculate_route(points)

    assert metrics["point_count"] == 3
    assert metrics["path_distance_km"] > 0
    assert metrics["straight_distance_km"] > 0
    assert route["type"] == "LineString"
    assert len(route["coordinates"]) == 3


def test_empty_route_has_zero_metrics():
    metrics, route = calculate_route([])

    assert metrics["point_count"] == 0
    assert metrics["path_distance_km"] == 0
    assert route is None
