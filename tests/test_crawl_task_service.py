import sqlite3
import threading
import time

import pytest

from api.services.crawl_task_service import CrawlTaskService, TaskConflictError


def make_service(tmp_path, crawl_func=None):
    db_path = tmp_path / "career.db"
    service = CrawlTaskService(db_path=db_path, crawl_func=crawl_func)
    service.ensure_schema()
    return service


def test_create_task_persists_configuration_and_rejects_second_active_task(tmp_path):
    service = make_service(tmp_path)

    task = service.create_task(keyword="Python", city="深圳", limit=3)

    assert task["status"] == "pending"
    assert task["keyword"] == "Python"
    with pytest.raises(TaskConflictError):
        service.create_task(keyword="Java", city="广州", limit=2)


def test_run_task_records_inserted_and_duplicate_results(tmp_path, monkeypatch):
    jobs = [
        {"source": "boss", "source_job_id": "a", "title": "Python", "company": "甲"},
        {"source": "boss", "source_job_id": "a", "title": "Python", "company": "甲"},
    ]

    def fake_crawl(**kwargs):
        for index, job in enumerate(jobs, start=1):
            kwargs["on_job"](job, index, len(jobs))
        return jobs

    service = make_service(tmp_path, fake_crawl)
    monkeypatch.setattr(service, "resolve_city_code", lambda city: "101280600")
    monkeypatch.setattr(service, "load_cookies", lambda: [{"name": "zp_at", "value": "x"}])
    task = service.create_task(keyword="Python", city="深圳", limit=2)

    service.run_task(task["id"])

    completed = service.get_task(task["id"])
    results = service.list_results(task["id"])
    assert completed["status"] == "succeeded"
    assert completed["processed_count"] == 2
    assert completed["inserted_count"] == 1
    assert completed["duplicate_count"] == 1
    assert [item["outcome"] for item in results] == ["inserted", "duplicate"]


def test_pause_resume_and_stop_are_cooperative(tmp_path):
    service = make_service(tmp_path)
    task = service.create_task(keyword="Python", city="深圳", limit=2)
    control = service.control_for(task["id"])

    service.request_pause(task["id"])
    reached_checkpoint = threading.Event()

    def wait_at_checkpoint():
        reached_checkpoint.set()
        control.checkpoint()

    worker = threading.Thread(target=wait_at_checkpoint)
    worker.start()
    reached_checkpoint.wait(1)
    time.sleep(0.05)
    assert worker.is_alive()
    assert service.get_task(task["id"])["status"] == "paused"

    service.request_resume(task["id"])
    worker.join(1)
    assert not worker.is_alive()

    service.request_stop(task["id"])
    with pytest.raises(InterruptedError):
        control.checkpoint()
    assert service.get_task(task["id"])["status"] == "stopped"


def test_startup_marks_interrupted_tasks_failed(tmp_path):
    service = make_service(tmp_path)
    task = service.create_task(keyword="Python", city="深圳", limit=1)
    with sqlite3.connect(service.db_path) as conn:
        conn.execute("UPDATE crawl_tasks SET status = 'running' WHERE id = ?", (task["id"],))

    count = service.fail_interrupted_tasks()

    assert count == 1
    assert service.get_task(task["id"])["status"] == "failed"
