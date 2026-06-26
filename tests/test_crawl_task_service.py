import pytest

from api.services.crawl_task_service import CrawlTaskService, TaskConflictError


def make_service(tmp_path):
    service = CrawlTaskService(db_path=tmp_path / "career.db")
    service.ensure_schema()
    with service._connect() as conn:
        career_id = conn.execute("INSERT INTO career_types (name, description) VALUES ('Java开发', '后端岗位')").lastrowid
    return service, int(career_id)


def test_create_task_requires_career_type_and_generates_chinese_batch_name(tmp_path):
    service, career_id = make_service(tmp_path)

    task = service.create_task(keyword="Java", city="深圳", limit=3, career_type_id=career_id)

    assert task["career_type_name"] == "Java开发"
    assert "Java开发" in task["batch_name"]
    assert task["status_label"] == "等待开始"
    with pytest.raises(TaskConflictError):
        service.create_task(keyword="Python", city="广州", limit=2, career_type_id=career_id)


def test_create_task_rejects_missing_or_disabled_career_type(tmp_path):
    service, career_id = make_service(tmp_path)
    with pytest.raises(ValueError, match="职业类型不存在或已停用"):
        service.create_task(keyword="Java", city="深圳", limit=3, career_type_id=999)
    with service._connect() as conn:
        conn.execute("UPDATE career_types SET enabled = 0 WHERE id = ?", (career_id,))
    with pytest.raises(ValueError, match="职业类型不存在或已停用"):
        service.create_task(keyword="Java", city="深圳", limit=3, career_type_id=career_id)
