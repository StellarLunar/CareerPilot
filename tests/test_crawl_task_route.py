from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


def test_crawl_task_routes_are_registered():
    paths = app.openapi()["paths"]
    assert "/api/crawl/tasks" in paths
    assert "/api/crawl/tasks/{task_id}" in paths
    assert "/api/crawl/tasks/{task_id}/logs" in paths
    assert "/api/crawl/tasks/{task_id}/results" in paths
    assert "/api/crawl/tasks/{task_id}/pause" in paths
    assert "/api/crawl/tasks/{task_id}/resume" in paths
    assert "/api/crawl/tasks/{task_id}/stop" in paths


def test_create_task_requires_ready_cookie(monkeypatch):
    monkeypatch.setattr("api.routes.crawl.get_cookie_status", lambda: {"ready": False})

    response = client.post(
        "/api/crawl/tasks",
        json={"keyword": "Python", "city": "深圳", "limit": 3, "risk_acknowledged": True},
    )

    assert response.status_code == 422


def test_create_task_starts_background_runner(monkeypatch):
    calls = []
    monkeypatch.setattr("api.routes.crawl.get_cookie_status", lambda: {"ready": True})
    monkeypatch.setattr(
        "api.routes.crawl.task_service.create_task",
        lambda **kwargs: {"id": 7, "status": "pending", **kwargs},
    )
    monkeypatch.setattr("api.routes.crawl.task_service.start_task", lambda task_id: calls.append(task_id))

    response = client.post(
        "/api/crawl/tasks",
        json={"keyword": "Python", "city": "深圳", "limit": 3, "risk_acknowledged": True},
    )

    assert response.status_code == 202
    assert calls == [7]
