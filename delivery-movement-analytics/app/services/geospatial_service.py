from pyproj import Geod

_GEOD = Geod(ellps="WGS84")


def _distance_m(a: dict, b: dict) -> float:
    _, _, distance = _GEOD.inv(a["longitude"], a["latitude"], b["longitude"], b["latitude"])
    return max(0.0, float(distance))


def calculate_route(points: list[dict]) -> tuple[dict, dict | None]:
    ordered = sorted(points, key=lambda point: point["captured_at"])
    if not ordered:
        return {
            "point_count": 0, "path_distance_km": 0.0, "straight_distance_km": 0.0,
            "average_speed_kmh": 0.0, "max_speed_kmh": 0.0, "active_duration_minutes": 0.0,
            "idle_duration_minutes": 0.0, "stop_count": 0, "route_efficiency_pct": 0.0,
        }, None

    path_distance = active_seconds = idle_seconds = stationary_seconds = 0.0
    moving_speeds: list[float] = []
    stops = 0
    for previous, current in zip(ordered, ordered[1:]):
        elapsed = max(0.0, (current["captured_at"] - previous["captured_at"]).total_seconds())
        distance = _distance_m(previous, current)
        speed = distance / elapsed if elapsed > 0 else 0.0
        path_distance += distance
        if speed < 0.8:
            idle_seconds += elapsed
            stationary_seconds += elapsed
        else:
            active_seconds += elapsed
            stationary_seconds = 0.0
            moving_speeds.append(speed * 3.6)
        if stationary_seconds >= 120 and stationary_seconds - elapsed < 120:
            stops += 1

    straight_distance = _distance_m(ordered[0], ordered[-1]) if len(ordered) > 1 else 0.0
    efficiency = straight_distance / path_distance * 100.0 if path_distance > 0 else 0.0
    route = {
        "type": "LineString",
        "coordinates": [[point["longitude"], point["latitude"]] for point in ordered],
    }
    metrics = {
        "point_count": len(ordered),
        "path_distance_km": round(path_distance / 1000, 3),
        "straight_distance_km": round(straight_distance / 1000, 3),
        "average_speed_kmh": round(sum(moving_speeds) / len(moving_speeds), 2) if moving_speeds else 0.0,
        "max_speed_kmh": round(max(moving_speeds), 2) if moving_speeds else 0.0,
        "active_duration_minutes": round(active_seconds / 60, 2),
        "idle_duration_minutes": round(idle_seconds / 60, 2),
        "stop_count": stops,
        "route_efficiency_pct": round(min(100.0, efficiency), 2),
        "start": {"latitude": ordered[0]["latitude"], "longitude": ordered[0]["longitude"]},
        "end": {"latitude": ordered[-1]["latitude"], "longitude": ordered[-1]["longitude"]},
        "started_at": ordered[0]["captured_at"].isoformat(),
        "ended_at": ordered[-1]["captured_at"].isoformat(),
    }
    return metrics, route
