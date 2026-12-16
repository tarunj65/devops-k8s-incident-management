from fastapi.testclient import TestClient

from app.main import app


def test_metrics_endpoint():
    with TestClient(app) as client:
        response = client.get("/")
        assert response.status_code == 200

        response = client.get("/metrics")

        assert response.status_code == 200
        assert "http_requests_total" in response.text
        assert "http_request_duration" in response.text
