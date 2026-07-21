"""Contract tests: Health and readiness endpoints."""


def test_health_returns_200(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


def test_ready_returns_200(client):
    response = client.get("/ready")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert "version" in data


def test_ready_includes_version(client):
    response = client.get("/ready")
    data = response.json()
    assert data["version"] == "0.2.0"


def test_openapi_docs_accessible(client):
    """The auto-generated OpenAPI docs endpoint should be reachable."""
    response = client.get("/openapi.json")
    assert response.status_code == 200
    data = response.json()
    assert "openapi" in data
    assert "paths" in data
    assert "/health" in data["paths"]
    assert "/ready" in data["paths"]
