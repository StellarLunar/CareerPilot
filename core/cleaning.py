import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any


FIELD_LABELS = {
    "title": "岗位标题",
    "company": "公司名称",
    "salary": "薪资",
    "salary_min": "最低月薪",
    "salary_max": "最高月薪",
    "city": "城市",
    "education": "学历",
    "experience": "工作经验",
    "company_size": "公司人数",
    "industry": "行业",
    "financing_stage": "融资阶段",
    "job_type": "岗位性质",
    "description": "岗位描述",
}


@dataclass
class CleaningEvaluation:
    cleaned: dict[str, Any]
    outcome: str
    failed_rule_ids: list[int]
    reasons: list[str]
    failure_reasons: list[dict[str, Any]]
    changes: list[dict[str, Any]]


def parse_salary(value: str | None) -> dict[str, int | str | None]:
    text = str(value or "").strip()
    result: dict[str, int | str | None] = {
        "salary_min": None,
        "salary_max": None,
        "salary_period": None,
        "salary_months": None,
    }
    months_match = re.search(r"[·x×*](\d{1,2})薪", text, re.IGNORECASE)
    result["salary_months"] = int(months_match.group(1)) if months_match else None
    daily = re.search(r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*元\s*/\s*天", text)
    if daily:
        result.update(salary_min=int(float(daily.group(1))), salary_max=int(float(daily.group(2))), salary_period="day")
        return result
    monthly = re.search(r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*[kK]", text)
    if monthly:
        result.update(salary_min=int(float(monthly.group(1)) * 1000), salary_max=int(float(monthly.group(2)) * 1000), salary_period="month")
        return result
    yearly = re.search(r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*[万wW]\s*/?\s*年", text)
    if yearly:
        result.update(salary_min=int(float(yearly.group(1)) * 10_000), salary_max=int(float(yearly.group(2)) * 10_000), salary_period="year")
    return result


def _text(value: Any) -> str:
    return "" if value is None else str(value)


def _normalize(job: dict[str, Any], rule: dict[str, Any], changes: list[dict[str, Any]]) -> None:
    field = rule["field"]
    operator = rule["operator"]
    parameters = rule.get("parameters") or {}
    before = job.get(field)
    if operator == "trim":
        job[field] = " ".join(_text(before).split())
    elif operator == "dedupe_lines":
        seen: set[str] = set()
        lines = []
        for line in _text(before).splitlines():
            cleaned_line = " ".join(line.split())
            if cleaned_line and cleaned_line not in seen:
                seen.add(cleaned_line)
                lines.append(cleaned_line)
        job[field] = "\n".join(lines)
    elif operator == "map":
        job[field] = (parameters.get("mapping") or {}).get(_text(before), before)
    elif operator == "regex_replace":
        job[field] = re.sub(str(parameters.get("pattern", "")), str(parameters.get("replacement", "")), _text(before))
    elif operator == "parse_salary":
        job.update(parse_salary(_text(before)))
    elif operator == "relocate_company_metadata":
        financing = {"未融资", "不需要融资", "天使轮", "A轮", "B轮", "C轮", "D轮及以上", "已上市"}
        size_pattern = re.compile(r"^(?:0-20|20-99|100-499|500-999|1000-9999|10000人以上)人?$")
        size = _text(job.get("company_size"))
        industry = _text(job.get("industry"))
        if size in financing:
            job["financing_stage"] = size
            if "人" in industry or size_pattern.match(industry):
                job["company_size"] = industry
                job["industry"] = ""
    if before != job.get(field):
        changes.append({"rule_id": rule["id"], "field": field, "before": before, "after": job.get(field)})


def _passes(value: Any, operator: str, parameters: dict[str, Any]) -> bool:
    text = _text(value).strip()
    target = parameters.get("value")
    values = [str(item) for item in parameters.get("values", [])]
    if operator == "required": return bool(text)
    if operator == "min_length": return len(text) >= int(target or 0)
    if operator == "equals": return text == _text(target)
    if operator == "in": return text in values
    if operator == "not_in": return text not in values
    if operator == "contains_any": return any(item and item in text for item in values)
    if operator == "contains_all": return all(item and item in text for item in values)
    if operator == "not_contains_any": return not any(item and item in text for item in values)
    if operator == "regex": return bool(re.search(str(target or ""), text))
    if operator in {"gte", "lte"}:
        try:
            number, expected = float(value), float(target)
        except (TypeError, ValueError):
            return False
        return number >= expected if operator == "gte" else number <= expected
    raise ValueError(f"不支持的规则操作符：{operator}")


def _failure_message(rule: dict[str, Any], actual: Any) -> str:
    field = rule["field"]
    label = FIELD_LABELS.get(field, field)
    operator = rule["operator"]
    parameters = rule.get("parameters") or {}
    target = parameters.get("value")
    values = [str(item) for item in parameters.get("values", [])]
    actual_text = _text(actual) or "空值"
    expected_text = "、".join(values) if values else _text(target)
    if operator == "required": return f"{label}为空，属于必填内容"
    if operator == "in": return f"{label}为“{actual_text}”，不符合允许范围“{expected_text}”"
    if operator == "not_in": return f"{label}为“{actual_text}”，命中了排除范围“{expected_text}”"
    if operator == "contains_any": return f"{label}缺少任一必需关键词“{expected_text}”"
    if operator == "contains_all": return f"{label}未包含全部必需关键词“{expected_text}”"
    if operator == "not_contains_any":
        hit = next((item for item in values if item and item in actual_text), expected_text)
        return f"{label}包含排除词“{hit}”"
    if operator == "gte": return f"{label}为“{actual_text}”，低于要求的“{expected_text}”"
    if operator == "lte": return f"{label}为“{actual_text}”，超过允许上限“{expected_text}”"
    if operator == "min_length": return f"{label}长度不足，至少需要{expected_text}个字符"
    if operator == "equals": return f"{label}为“{actual_text}”，要求为“{expected_text}”"
    if operator == "regex": return f"{label}“{actual_text}”不符合指定格式"
    return f"{label}未通过规则“{rule.get('name', '未命名规则')}”"


def apply_rule_set(job: dict[str, Any], groups: list[dict[str, Any]], rules: list[dict[str, Any]]) -> CleaningEvaluation:
    cleaned = dict(job)
    changes: list[dict[str, Any]] = []
    enabled = [rule for rule in rules if rule.get("enabled", True)]
    for rule in sorted((item for item in enabled if item.get("phase") == "normalize"), key=lambda item: item.get("position", 0)):
        _normalize(cleaned, rule, changes)

    group_map = {group["id"]: group for group in groups}
    grouped: dict[Any, list[tuple[dict[str, Any], bool]]] = {}
    for rule in sorted((item for item in enabled if item.get("phase") == "filter"), key=lambda item: item.get("position", 0)):
        grouped.setdefault(rule.get("group_id"), []).append((rule, _passes(cleaned.get(rule["field"]), rule["operator"], rule.get("parameters") or {})))

    failed: list[dict[str, Any]] = []
    for group_id, evaluations in grouped.items():
        logic = str(group_map.get(group_id, {}).get("logic", "and")).lower()
        if (any(ok for _, ok in evaluations) if logic == "or" else all(ok for _, ok in evaluations)):
            continue
        failures = evaluations if logic == "or" else [(rule, ok) for rule, ok in evaluations if not ok]
        for rule, _ in failures:
            parameters = rule.get("parameters") or {}
            actual = cleaned.get(rule["field"])
            failed.append({
                "rule_id": int(rule["id"]),
                "rule_name": str(rule.get("name") or "未命名规则"),
                "field": rule["field"],
                "field_label": FIELD_LABELS.get(rule["field"], rule["field"]),
                "actual_value": actual,
                "expected_value": parameters.get("values", parameters.get("value")),
                "message": str(rule.get("message") or _failure_message(rule, actual)),
                "matched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            })
    return CleaningEvaluation(
        cleaned=cleaned,
        outcome="rejected" if failed else "passed",
        failed_rule_ids=[item["rule_id"] for item in failed],
        reasons=[item["message"] for item in failed],
        failure_reasons=failed,
        changes=changes,
    )
