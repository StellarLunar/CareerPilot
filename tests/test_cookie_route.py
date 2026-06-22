from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


def test_cookie_routes_are_registered():
    paths = app.openapi()["paths"]
    assert "/api/crawl/cookies/status" in paths
    assert "/api/crawl/cookies/history" in paths
    assert "/api/crawl/cookies" in paths
    assert "/api/crawl/cookies/validate" in paths


def test_cookie_history_response_never_exposes_cookie_json(monkeypatch):
    monkeypatch.setattr(
        "api.routes.crawl.list_cookie_history",
        lambda limit=20: [{"id": 1, "cookie_fingerprint": "abc", "validation_status": "valid"}],
    )

    response = client.get("/api/crawl/cookies/history")

    assert response.status_code == 200
    assert response.json()["items"][0]["cookie_fingerprint"] == "abc"
    assert "cookie_json" not in response.text


def test_put_cookie_returns_validation_result(monkeypatch):
    monkeypatch.setattr(
        "api.routes.crawl.submit_cookie",
        lambda content: {"id": 9, "validation_status": "valid", "is_active": True},
    )

    response = client.put("/api/crawl/cookies", json={"content": "cookie text"})

    assert response.status_code == 200
    assert response.json()["id"] == 9
