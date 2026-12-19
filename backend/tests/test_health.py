from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)


def test_root_endpoint():
    res = client.get("/")
    assert res.status_code == 200
    body = res.json()
    assert "CBHAM" in body["service"]
    assert body["docs"] == "/api/v1/docs"


def test_health_endpoint():
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "cbham-backend"
    assert "timestamp" in body
