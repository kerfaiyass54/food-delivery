import numpy as np
from sklearn.ensemble import IsolationForest


def analyse_segment_samples(samples: list[dict], metrics: dict) -> tuple[list[dict], list[dict]]:
    anomalies: list[dict] = []
    insights: list[dict] = []

    if len(samples) >= 10:
        features = np.asarray([
            [
                float(sample["speed_kmh"]),
                float(sample["distance_m"]),
                float(sample["duration_seconds"]),
                float(sample["accuracy_m"]),
            ]
            for sample in samples
        ], dtype=float)
        model = IsolationForest(
            n_estimators=160,
            contamination=0.06,
            random_state=42,
        )
        labels = model.fit_predict(features)
        scores = model.decision_function(features)
        for index, label in enumerate(labels):
            if label == -1:
                anomaly = {
                    "captured_at": samples[index]["captured_at"],
                    "type": "unusual_segment",
                    "speed_kmh": round(float(features[index][0]), 2),
                    "distance_m": round(float(features[index][1]), 2),
                    "model_score": round(float(scores[index]), 4),
                    "severity": "review",
                    "explanation": "This segment differs from the movement patterns in the selected history window.",
                }
                if samples[index].get("session_id"):
                    anomaly["session_id"] = samples[index]["session_id"]
                anomalies.append(anomaly)
        insights.append({
            "kind": "ml_pattern_scan",
            "title": "Movement pattern scan completed",
            "detail": f"Isolation Forest compared {len(samples)} route segments and flagged {len(anomalies)} potential outliers.",
            "confidence": "exploratory",
        })
    else:
        insights.append({
            "kind": "data_quality",
            "title": "More route history is needed",
            "detail": "At least 10 valid route segments are needed before the anomaly model can compare movement patterns.",
            "confidence": "informational",
        })

    if metrics["point_count"] < 2:
        insights.append({
            "kind": "coverage",
            "title": "Limited GPS coverage",
            "detail": "This journey has fewer than two location points, so route distance and efficiency cannot be evaluated.",
            "confidence": "informational",
        })
    elif metrics["idle_duration_minutes"] >= 10:
        insights.append({
            "kind": "dwell",
            "title": "Stationary time detected",
            "detail": f"Approximately {metrics['idle_duration_minutes']:.1f} minutes were recorded at low movement speed. Stops may include waiting or GPS drift.",
            "confidence": "observational",
        })

    return anomalies, insights


def analyse_patterns(points: list[dict], segments: list[dict], metrics: dict) -> tuple[list[dict], list[dict]]:
    ordered_points = sorted(points, key=lambda point: point["captured_at"])
    samples = [
        {**segment, "accuracy_m": point["accuracy_m"]}
        for segment, point in zip(segments, ordered_points[1:])
    ]
    return analyse_segment_samples(samples, metrics)
