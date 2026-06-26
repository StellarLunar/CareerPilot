from core.cleaning import apply_rule_set, parse_salary


def test_parse_salary_supports_monthly_salary_and_months():
    assert parse_salary("12-18K·14薪") == {
        "salary_min": 12000,
        "salary_max": 18000,
        "salary_period": "month",
        "salary_months": 14,
    }


def test_failed_rules_return_structured_chinese_reasons_without_failure_action():
    job = {
        "title": "Java销售顾问",
        "education": "大专",
        "experience": "5年以上",
        "company_size": "0-20人",
        "salary_min": 8000,
    }
    rules = [
        {"id": 1, "group_id": 1, "name": "学历要求", "phase": "filter", "field": "education", "operator": "in", "parameters": {"values": ["本科", "硕士"]}, "enabled": True},
        {"id": 2, "group_id": 1, "name": "最低月薪", "phase": "filter", "field": "salary_min", "operator": "gte", "parameters": {"value": 10000}, "enabled": True},
        {"id": 3, "group_id": 1, "name": "标题排除词", "phase": "filter", "field": "title", "operator": "not_contains_any", "parameters": {"values": ["销售"]}, "enabled": True},
    ]

    result = apply_rule_set(job, [{"id": 1, "logic": "and"}], rules)

    assert result.outcome == "rejected"
    assert len(result.failure_reasons) == 3
    assert result.failure_reasons[0]["rule_name"] == "学历要求"
    assert result.failure_reasons[0]["actual_value"] == "大专"
    assert "本科、硕士" in result.failure_reasons[0]["message"]
    assert "8000" in result.failure_reasons[1]["message"]
    assert "销售" in result.failure_reasons[2]["message"]
    assert all(reason["message"] and not reason["message"].isascii() for reason in result.failure_reasons)


def test_disabled_rule_does_not_participate():
    result = apply_rule_set(
        {"education": "大专"},
        [{"id": 1, "logic": "and"}],
        [{"id": 1, "group_id": 1, "name": "学历", "phase": "filter", "field": "education", "operator": "in", "parameters": {"values": ["本科"]}, "enabled": False}],
    )
    assert result.outcome == "passed"
    assert result.failure_reasons == []
