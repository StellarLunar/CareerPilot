from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


def test_crawl_task_openapi_requires_career_type():
    schema = app.openapi()["components"]["schemas"]["CrawlTaskCreateRequest"]
    assert "career_type_id" in schema["required"]


def test_create_task_requires_ready_cookie_and_career_type(monkeypatch):
    monkeypatch.setattr("api.routes.crawl.get_cookie_status", lambda: {"ready": False})
    response = client.post("/api/crawl/tasks", json={"career_type_id":1,"keyword":"Java","city":"深圳","limit":3,"risk_acknowledged":True})
    assert response.status_code == 422
    assert "Cookie" in response.json()["detail"]
