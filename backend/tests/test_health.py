from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint_returns_status() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code in {200, 503}
    payload = response.json()
    assert "status" in payload
    assert "checks" in payload

