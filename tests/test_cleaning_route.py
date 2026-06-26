from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.routes import cleaning as cleaning_route
from api.services.cleaning_service import CleaningService


def make_client(tmp_path, monkeypatch):
    service = CleaningService(tmp_path / "route.db")
    service.ensure_schema()
    monkeypatch.setattr(cleaning_route, "service", service)
    app = FastAPI()
    app.include_router(cleaning_route.router)
    return TestClient(app), service


def test_career_type_and_cleaning_routes_use_chinese_labels(tmp_path, monkeypatch):
    client, service = make_client(tmp_path, monkeypatch)
    career = client.post("/api/career-types", json={"name": "Java开发", "description": "后端"})
    assert career.status_code == 200
    career_id = career.json()["id"]
    with service.connect() as conn:
        job_id = conn.execute("INSERT INTO jobs (source,source_job_id,title,salary) VALUES ('boss','api-1','Java工程师','8-12K')").lastrowid
        conn.execute("INSERT INTO job_career_records (raw_job_id,career_type_id) VALUES (?,?)", (job_id,career_id))
    rule_set = client.post("/api/cleaning/rule-sets", json={"name":"Java规则","career_type_id":career_id,"groups":[{"name":"薪资","rules":[
        {"name":"解析薪资","phase":"normalize","field":"salary","operator":"parse_salary","parameters":{}},
        {"name":"最低月薪","phase":"filter","field":"salary_min","operator":"gte","parameters":{"value":10000}},
    ]}]}).json()
    client.post(f"/api/cleaning/rule-sets/{rule_set['id']}/activate")
    preview = client.post("/api/cleaning/preview", json={"rule_set_id":rule_set["id"],"career_type_id":career_id,"scope_type":"unprocessed"})
    assert preview.status_code == 200
    assert preview.json()["samples"][0]["outcome_label"] == "未通过"
    assert "最低月薪" in preview.json()["samples"][0]["failure_reasons"][0]["message"]


def test_preview_requires_career_type_and_chinese_validation(tmp_path, monkeypatch):
    client, _ = make_client(tmp_path, monkeypatch)
    response = client.post("/api/cleaning/preview", json={"rule_set_id":1,"scope_type":"unprocessed"})
    assert response.status_code == 422
