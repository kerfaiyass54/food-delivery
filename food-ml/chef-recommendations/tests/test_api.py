from fastapi.testclient import TestClient

from chef_recommendations.api.main import app


def test_health_endpoint_does_not_require_database_or_kaggle_files():
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
