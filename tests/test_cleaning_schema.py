import sqlite3

from api.services.cleaning_service import CleaningService


def make_service(tmp_path):
    service = CleaningService(tmp_path / "cleaning.db")
    service.ensure_schema()
    career = service.create_career_type(name="Java开发", description="后端岗位")
    return service, career


def seed_record(service, career_id, source_job_id="raw-1", salary="8-12K"):
    with service.connect() as conn:
        job_id = conn.execute(
            "INSERT INTO jobs (source, source_job_id, title, company, salary, city, education, experience, company_size, description) VALUES ('boss', ?, 'Java开发工程师', '示例科技', ?, '深圳', '大专', '3-5年', '20-99人', '负责Java开发')",
            (source_job_id, salary),
        ).lastrowid
        record_id = conn.execute(
            "INSERT INTO job_career_records (raw_job_id, career_type_id) VALUES (?, ?)",
            (job_id, career_id),
        ).lastrowid
    return int(record_id)


def create_rules(service, career_id, minimum=10000):
    rule_set = service.create_rule_set(
        name="Java规则",
        career_type_id=career_id,
        groups=[{"name": "基础条件", "logic": "and", "rules": [
            {"name": "解析薪资", "phase": "normalize", "field": "salary", "operator": "parse_salary", "parameters": {}},
            {"name": "最低月薪", "phase": "filter", "field": "salary_min", "operator": "gte", "parameters": {"value": minimum}},
        ]}],
    )
    service.activate_rule_set(rule_set["id"])
    return rule_set["id"]


def test_schema_contains_career_records_and_two_round_statuses(tmp_path):
    service, _ = make_service(tmp_path)
    with sqlite3.connect(service.db_path) as conn:
        tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        columns = {row[1] for row in conn.execute("PRAGMA table_info(job_career_records)")}
    assert {"career_types", "job_career_records", "job_review_events", "cleaned_jobs"}.issubset(tables)
    assert {"rule_status", "ai_status", "failure_reasons_json"}.issubset(columns)


def test_preview_scope_and_first_round_syncs_final_jobs_immediately(tmp_path):
    service, career = make_service(tmp_path)
    seed_record(service, career["id"], "low", "8-12K")
    seed_record(service, career["id"], "high", "12-18K")
    rule_set_id = create_rules(service, career["id"])

    preview = service.preview(rule_set_id=rule_set_id, career_type_id=career["id"], scope_type="unprocessed")
    assert preview["counts"] == {"total": 2, "passed": 1, "rejected": 1, "error": 0}
    assert preview["samples"][0]["failure_reasons"]

    task = service.create_task(
        rule_set_id=rule_set_id,
        career_type_id=career["id"],
        scope_type="unprocessed",
        preview_token=preview["preview_token"],
    )
    assert task["status_label"] == "已完成"
    with service.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM cleaned_jobs").fetchone()[0] == 1
        statuses = [row[0] for row in conn.execute("SELECT rule_status FROM job_career_records ORDER BY id")]
    assert statuses == ["rejected", "passed"]


def test_manual_review_can_pull_back_and_remove_passed_job(tmp_path):
    service, career = make_service(tmp_path)
    record_id = seed_record(service, career["id"], salary="8-12K")
    rule_set_id = create_rules(service, career["id"])
    preview = service.preview(rule_set_id=rule_set_id, career_type_id=career["id"], scope_type="unprocessed")
    service.create_task(rule_set_id=rule_set_id, career_type_id=career["id"], scope_type="unprocessed", preview_token=preview["preview_token"])

    approved = service.review_record(record_id, round_name="rule", decision="approve", edited_fields={"salary_min": 10000}, note="人工确认")
    assert approved["rule_status_label"] == "已通过"
    with service.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM cleaned_jobs").fetchone()[0] == 1

    rejected = service.review_record(record_id, round_name="rule", decision="reject", note="岗位不合适")
    assert rejected["rule_status_label"] == "未通过"
    with service.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM cleaned_jobs").fetchone()[0] == 0


def test_ai_reject_removes_job_but_ai_error_keeps_it(tmp_path):
    service, career = make_service(tmp_path)
    seed_record(service, career["id"], salary="12-18K")
    rule_set_id = create_rules(service, career["id"])
    preview = service.preview(rule_set_id=rule_set_id, career_type_id=career["id"], scope_type="unprocessed")
    task = service.create_task(rule_set_id=rule_set_id, career_type_id=career["id"], scope_type="unprocessed", preview_token=preview["preview_token"])
    profile = service.create_ai_profile(name="Java AI", career_type_id=career["id"], target_role="Java开发", focus=[], blockers=[], pass_score=75, min_confidence=.8, model="test")

    service.run_ai_task(cleaning_task_id=task["id"], profile_id=profile["id"], confirmed=True, evaluator=lambda **_: {"score": 20, "confidence": .9, "decision": "reject", "summary": "方向不匹配", "reasons": ["岗位以销售为主"], "risks": [], "blocked_signals": ["销售"], "raw_response": "{}", "prompt_tokens": 1, "completion_tokens": 1})
    with service.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM cleaned_jobs").fetchone()[0] == 0
        assert conn.execute("SELECT ai_status FROM job_career_records").fetchone()[0] == "rejected"

    service.review_record(1, round_name="ai", decision="approve", note="人工拉回")
    service.run_ai_task(cleaning_task_id=task["id"], profile_id=profile["id"], confirmed=True, evaluator=lambda **_: (_ for _ in ()).throw(TimeoutError("timeout")))
    assert service.list_records(career["id"])[0]["ai_status_label"] == "AI调用失败"
    with service.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM cleaned_jobs").fetchone()[0] == 1
        assert conn.execute("SELECT ai_status FROM job_career_records").fetchone()[0] == "error"
