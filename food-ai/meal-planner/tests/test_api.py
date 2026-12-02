from fastapi.testclient import TestClient

from meal_planner.api.main import app


def test_health_endpoint_does_not_initialize_database():
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
