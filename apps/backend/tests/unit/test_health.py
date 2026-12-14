from rest_framework.test import APIClient


def test_health_endpoint_ok():
    response = APIClient().get("/api/v1/health/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
