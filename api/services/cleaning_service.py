import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any, Callable

from core.cleaning import apply_rule_set
from core.db import init_db


STATUS_LABELS = {
    "unprocessed": "未清洗",
    "passed": "已通过",
    "rejected": "未通过",
    "error": "处理异常",
    "not_started": "未启动",
    "running": "处理中",
    "pending": "等待开始",
    "succeeded": "已完成",
    "failed": "执行失败",
    "stopped": "已停止",
}


class CleaningService:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def ensure_schema(self) -> None:
        init_db(str(self.db_path))
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS career_types (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    description TEXT NOT NULL DEFAULT '',
                    enabled INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS job_career_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    raw_job_id INTEGER NOT NULL,
                    career_type_id INTEGER NOT NULL,
                    latest_crawl_task_id INTEGER,
                    rule_status TEXT NOT NULL DEFAULT 'unprocessed',
                    ai_status TEXT NOT NULL DEFAULT 'not_started',
                    cleaned_json TEXT,
                    failure_reasons_json TEXT NOT NULL DEFAULT '[]',
                    ai_score INTEGER,
                    ai_confidence REAL,
                    ai_summary TEXT,
                    ai_reasons_json TEXT NOT NULL DEFAULT '[]',
                    ai_risks_json TEXT NOT NULL DEFAULT '[]',
                    latest_cleaning_task_id INTEGER,
                    latest_ai_task_id INTEGER,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(raw_job_id, career_type_id),
                    FOREIGN KEY(raw_job_id) REFERENCES jobs(id),
                    FOREIGN KEY(career_type_id) REFERENCES career_types(id)
                );
                CREATE TABLE IF NOT EXISTS cleaning_rule_sets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    career_type_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    version INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL DEFAULT 'draft',
                    parent_id INTEGER,
                    top_logic TEXT NOT NULL DEFAULT 'and',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(career_type_id) REFERENCES career_types(id)
                );
                CREATE TABLE IF NOT EXISTS cleaning_rule_groups (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    rule_set_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    logic TEXT NOT NULL DEFAULT 'and',
                    position INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY(rule_set_id) REFERENCES cleaning_rule_sets(id)
                );
                CREATE TABLE IF NOT EXISTS cleaning_rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    rule_set_id INTEGER NOT NULL,
                    group_id INTEGER,
                    name TEXT NOT NULL,
                    phase TEXT NOT NULL,
                    field TEXT NOT NULL,
                    operator TEXT NOT NULL,
                    parameters_json TEXT NOT NULL DEFAULT '{}',
                    message TEXT,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    position INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY(rule_set_id) REFERENCES cleaning_rule_sets(id),
                    FOREIGN KEY(group_id) REFERENCES cleaning_rule_groups(id)
                );
                CREATE TABLE IF NOT EXISTS cleaning_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    career_type_id INTEGER NOT NULL,
                    crawl_task_id INTEGER,
                    scope_type TEXT NOT NULL,
                    rule_set_id INTEGER NOT NULL,
                    rule_snapshot_json TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    total_count INTEGER NOT NULL DEFAULT 0,
                    processed_count INTEGER NOT NULL DEFAULT 0,
                    passed_count INTEGER NOT NULL DEFAULT 0,
                    rejected_count INTEGER NOT NULL DEFAULT 0,
                    error_count INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    finished_at TEXT,
                    FOREIGN KEY(career_type_id) REFERENCES career_types(id),
                    FOREIGN KEY(rule_set_id) REFERENCES cleaning_rule_sets(id)
                );
                CREATE TABLE IF NOT EXISTS cleaning_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL,
                    job_career_record_id INTEGER NOT NULL,
                    outcome TEXT NOT NULL,
                    original_json TEXT NOT NULL,
                    cleaned_json TEXT NOT NULL,
                    failure_reasons_json TEXT NOT NULL DEFAULT '[]',
                    changes_json TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(task_id, job_career_record_id),
                    FOREIGN KEY(task_id) REFERENCES cleaning_tasks(id),
                    FOREIGN KEY(job_career_record_id) REFERENCES job_career_records(id)
                );
                CREATE TABLE IF NOT EXISTS ai_cleaning_profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    career_type_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    target_role TEXT NOT NULL,
                    focus_json TEXT NOT NULL DEFAULT '[]',
                    blockers_json TEXT NOT NULL DEFAULT '[]',
                    pass_score INTEGER NOT NULL DEFAULT 75,
                    min_confidence REAL NOT NULL DEFAULT 0.8,
                    model TEXT,
                    version INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL DEFAULT 'active',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(career_type_id) REFERENCES career_types(id)
                );
                CREATE TABLE IF NOT EXISTS ai_cleaning_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    cleaning_task_id INTEGER NOT NULL,
                    profile_id INTEGER NOT NULL,
                    profile_snapshot_json TEXT NOT NULL,
                    resume_id INTEGER,
                    resume_snapshot TEXT,
                    status TEXT NOT NULL DEFAULT 'pending',
                    total_count INTEGER NOT NULL DEFAULT 0,
                    processed_count INTEGER NOT NULL DEFAULT 0,
                    passed_count INTEGER NOT NULL DEFAULT 0,
                    rejected_count INTEGER NOT NULL DEFAULT 0,
                    error_count INTEGER NOT NULL DEFAULT 0,
                    prompt_tokens INTEGER NOT NULL DEFAULT 0,
                    completion_tokens INTEGER NOT NULL DEFAULT 0,
                    estimated_cost REAL NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    finished_at TEXT
                );
                CREATE TABLE IF NOT EXISTS ai_cleaning_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ai_task_id INTEGER NOT NULL,
                    job_career_record_id INTEGER NOT NULL,
                    score INTEGER,
                    confidence REAL,
                    decision TEXT NOT NULL,
                    summary TEXT,
                    reasons_json TEXT NOT NULL DEFAULT '[]',
                    risks_json TEXT NOT NULL DEFAULT '[]',
                    blocked_signals_json TEXT NOT NULL DEFAULT '[]',
                    raw_response TEXT,
                    error_message TEXT,
                    prompt_tokens INTEGER NOT NULL DEFAULT 0,
                    completion_tokens INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(ai_task_id) REFERENCES ai_cleaning_tasks(id),
                    FOREIGN KEY(job_career_record_id) REFERENCES job_career_records(id)
                );
                CREATE TABLE IF NOT EXISTS cleaned_jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    raw_job_id INTEGER NOT NULL,
                    career_type_id INTEGER NOT NULL,
                    source TEXT NOT NULL,
                    source_job_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    company TEXT,
                    salary TEXT,
                    salary_min INTEGER,
                    salary_max INTEGER,
                    salary_period TEXT,
                    salary_months INTEGER,
                    city TEXT,
                    experience TEXT,
                    education TEXT,
                    company_size TEXT,
                    financing_stage TEXT,
                    industry TEXT,
                    job_type TEXT,
                    description TEXT,
                    job_url TEXT,
                    accepted_via TEXT NOT NULL,
                    job_career_record_id INTEGER NOT NULL,
                    filter_status TEXT NOT NULL DEFAULT 'passed',
                    review_status TEXT NOT NULL DEFAULT 'pending',
                    application_status TEXT NOT NULL DEFAULT 'not_applied',
                    applied_at TEXT,
                    notes TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(raw_job_id, career_type_id),
                    FOREIGN KEY(raw_job_id) REFERENCES jobs(id),
                    FOREIGN KEY(career_type_id) REFERENCES career_types(id)
                );
                CREATE TABLE IF NOT EXISTS job_review_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_career_record_id INTEGER NOT NULL,
                    round_name TEXT NOT NULL,
                    previous_status TEXT NOT NULL,
                    new_status TEXT NOT NULL,
                    edited_fields_json TEXT NOT NULL DEFAULT '{}',
                    note TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(job_career_record_id) REFERENCES job_career_records(id)
                );
                CREATE INDEX IF NOT EXISTS idx_job_career_scope ON job_career_records(career_type_id, rule_status, ai_status);
                CREATE INDEX IF NOT EXISTS idx_cleaned_jobs_career ON cleaned_jobs(career_type_id, id);
                """
            )

    @staticmethod
    def status_label(status: str) -> str:
        return STATUS_LABELS.get(status, "未知状态")

    def _with_labels(self, row: dict) -> dict:
        for key in ("status", "rule_status", "ai_status"):
            if key in row:
                row[f"{key}_label"] = "AI调用失败" if key == "ai_status" and row[key] == "error" else self.status_label(str(row[key]))
        return row

    def create_career_type(self, *, name: str, description: str = "") -> dict:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("职业类型名称不能为空")
        try:
            with self.connect() as conn:
                cursor = conn.execute("INSERT INTO career_types (name, description) VALUES (?, ?)", (clean_name, description.strip()))
                return dict(conn.execute("SELECT * FROM career_types WHERE id = ?", (cursor.lastrowid,)).fetchone())
        except sqlite3.IntegrityError as exc:
            raise ValueError("职业类型名称已存在") from exc

    def list_career_types(self, *, include_disabled: bool = False) -> list[dict]:
        with self.connect() as conn:
            sql = "SELECT * FROM career_types" + ("" if include_disabled else " WHERE enabled = 1") + " ORDER BY enabled DESC, id DESC"
            return [dict(row) for row in conn.execute(sql)]

    def update_career_type(self, career_type_id: int, *, name: str | None = None, description: str | None = None, enabled: bool | None = None) -> dict:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM career_types WHERE id = ?", (career_type_id,)).fetchone()
            if not row:
                raise KeyError(career_type_id)
            conn.execute(
                "UPDATE career_types SET name = ?, description = ?, enabled = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (name.strip() if name is not None else row["name"], description.strip() if description is not None else row["description"], int(enabled) if enabled is not None else row["enabled"], career_type_id),
            )
            return dict(conn.execute("SELECT * FROM career_types WHERE id = ?", (career_type_id,)).fetchone())

    def create_rule_set(self, *, name: str, career_type_id: int, description: str = "", groups: list[dict] | None = None) -> dict:
        with self.connect() as conn:
            if not conn.execute("SELECT 1 FROM career_types WHERE id = ? AND enabled = 1", (career_type_id,)).fetchone():
                raise ValueError("职业类型不存在或已停用")
            cursor = conn.execute("INSERT INTO cleaning_rule_sets (career_type_id, name, description) VALUES (?, ?, ?)", (career_type_id, name.strip(), description.strip()))
            rule_set_id = int(cursor.lastrowid)
            for group_position, group in enumerate(groups or []):
                group_cursor = conn.execute("INSERT INTO cleaning_rule_groups (rule_set_id, name, logic, position) VALUES (?, ?, ?, ?)", (rule_set_id, group.get("name", f"条件组{group_position + 1}"), group.get("logic", "and"), group_position))
                for rule_position, rule in enumerate(group.get("rules", [])):
                    conn.execute(
                        "INSERT INTO cleaning_rules (rule_set_id, group_id, name, phase, field, operator, parameters_json, message, enabled, position) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (rule_set_id, group_cursor.lastrowid, rule.get("name", f"规则{rule_position + 1}"), rule["phase"], rule["field"], rule["operator"], json.dumps(rule.get("parameters", {}), ensure_ascii=False), rule.get("message"), int(rule.get("enabled", True)), rule_position),
                    )
            return dict(conn.execute("SELECT * FROM cleaning_rule_sets WHERE id = ?", (rule_set_id,)).fetchone())

    def list_rule_sets(self, career_type_id: int | None = None) -> list[dict]:
        with self.connect() as conn:
            if career_type_id:
                rows = conn.execute("SELECT * FROM cleaning_rule_sets WHERE career_type_id = ? ORDER BY id DESC", (career_type_id,))
            else:
                rows = conn.execute("SELECT * FROM cleaning_rule_sets ORDER BY id DESC")
            return [dict(row) for row in rows]

    def activate_rule_set(self, rule_set_id: int) -> dict:
        with self.connect() as conn:
            if not conn.execute("SELECT 1 FROM cleaning_rule_sets WHERE id = ?", (rule_set_id,)).fetchone():
                raise KeyError(rule_set_id)
            conn.execute("UPDATE cleaning_rule_sets SET status = 'active', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (rule_set_id,))
            return dict(conn.execute("SELECT * FROM cleaning_rule_sets WHERE id = ?", (rule_set_id,)).fetchone())

    def _snapshot(self, rule_set_id: int) -> dict:
        with self.connect() as conn:
            rule_set = conn.execute("SELECT * FROM cleaning_rule_sets WHERE id = ?", (rule_set_id,)).fetchone()
            if not rule_set:
                raise KeyError(rule_set_id)
            groups = [dict(row) for row in conn.execute("SELECT * FROM cleaning_rule_groups WHERE rule_set_id = ? ORDER BY position, id", (rule_set_id,))]
            rules = []
            for row in conn.execute("SELECT * FROM cleaning_rules WHERE rule_set_id = ? ORDER BY position, id", (rule_set_id,)):
                item = dict(row)
                item["parameters"] = json.loads(item.pop("parameters_json"))
                item["enabled"] = bool(item["enabled"])
                rules.append(item)
            return {"rule_set": dict(rule_set), "groups": groups, "rules": rules}

    def _eligible_records(self, *, career_type_id: int, scope_type: str, crawl_task_id: int | None = None) -> list[dict]:
        if scope_type not in {"batch", "unprocessed", "rejected"}:
            raise ValueError("不支持的清洗范围")
        if scope_type == "batch" and not crawl_task_id:
            raise ValueError("按批次清洗时必须选择抓取批次")
        with self.connect() as conn:
            base = "SELECT r.id AS job_career_record_id, j.* FROM job_career_records r JOIN jobs j ON j.id = r.raw_job_id"
            if scope_type == "batch":
                rows = conn.execute(base + " JOIN crawl_task_results cr ON cr.job_id = j.id WHERE r.career_type_id = ? AND cr.task_id = ? ORDER BY r.id", (career_type_id, crawl_task_id))
            elif scope_type == "unprocessed":
                rows = conn.execute(base + " WHERE r.career_type_id = ? AND r.rule_status = 'unprocessed' ORDER BY r.id", (career_type_id,))
            else:
                rows = conn.execute(base + " WHERE r.career_type_id = ? AND r.rule_status IN ('rejected', 'error') ORDER BY r.id", (career_type_id,))
            return [dict(row) for row in rows]

    @staticmethod
    def _preview_token(snapshot: dict, records: list[dict], career_type_id: int, scope_type: str, crawl_task_id: int | None) -> str:
        payload = {"snapshot": snapshot, "record_ids": [row["job_career_record_id"] for row in records], "career_type_id": career_type_id, "scope_type": scope_type, "crawl_task_id": crawl_task_id}
        return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()

    def preview(self, *, rule_set_id: int, career_type_id: int, scope_type: str, crawl_task_id: int | None = None, sample_limit: int = 50) -> dict:
        snapshot = self._snapshot(rule_set_id)
        if snapshot["rule_set"]["career_type_id"] != career_type_id:
            raise ValueError("规则方案与所选职业类型不一致")
        records = self._eligible_records(career_type_id=career_type_id, scope_type=scope_type, crawl_task_id=crawl_task_id)
        samples, counts = [], {"total": len(records), "passed": 0, "rejected": 0, "error": 0}
        for row in records:
            try:
                result = apply_rule_set(row, snapshot["groups"], snapshot["rules"])
                counts[result.outcome] += 1
                if len(samples) < sample_limit:
                    samples.append({"job_career_record_id": row["job_career_record_id"], "title": row.get("title"), "company": row.get("company"), "outcome": result.outcome, "outcome_label": self.status_label(result.outcome), "failure_reasons": result.failure_reasons, "changes": result.changes})
            except Exception as exc:
                counts["error"] += 1
                if len(samples) < sample_limit:
                    samples.append({"job_career_record_id": row["job_career_record_id"], "title": row.get("title"), "company": row.get("company"), "outcome": "error", "outcome_label": "处理异常", "failure_reasons": [{"message": f"规则处理异常：{exc}"}], "changes": []})
        return {"rule_set_id": rule_set_id, "career_type_id": career_type_id, "scope_type": scope_type, "crawl_task_id": crawl_task_id, "counts": counts, "samples": samples, "preview_token": self._preview_token(snapshot, records, career_type_id, scope_type, crawl_task_id)}

    def _sync_final(self, conn: sqlite3.Connection, record_id: int, *, accepted_via: str) -> None:
        row = conn.execute("SELECT r.*, j.* FROM job_career_records r JOIN jobs j ON j.id = r.raw_job_id WHERE r.id = ?", (record_id,)).fetchone()
        if not row:
            raise KeyError(record_id)
        item = dict(row)
        if item["rule_status"] != "passed" or item["ai_status"] == "rejected":
            conn.execute("DELETE FROM cleaned_jobs WHERE job_career_record_id = ?", (record_id,))
            return
        cleaned = json.loads(item.get("cleaned_json") or "{}")
        merged = {**item, **cleaned}
        fields = ["source", "source_job_id", "title", "company", "salary", "salary_min", "salary_max", "salary_period", "salary_months", "city", "experience", "education", "company_size", "financing_stage", "industry", "job_type", "description", "job_url"]
        values = [merged.get(field) for field in fields]
        conn.execute(
            f"INSERT INTO cleaned_jobs (raw_job_id, career_type_id, {', '.join(fields)}, accepted_via, job_career_record_id) VALUES (?, ?, {', '.join('?' for _ in fields)}, ?, ?) ON CONFLICT(raw_job_id, career_type_id) DO UPDATE SET {', '.join(f'{field}=excluded.{field}' for field in fields)}, accepted_via=excluded.accepted_via, updated_at=CURRENT_TIMESTAMP",
            [item["raw_job_id"], item["career_type_id"], *values, accepted_via, record_id],
        )

    def create_task(self, *, rule_set_id: int, career_type_id: int, scope_type: str, preview_token: str, crawl_task_id: int | None = None) -> dict:
        snapshot = self._snapshot(rule_set_id)
        records = self._eligible_records(career_type_id=career_type_id, scope_type=scope_type, crawl_task_id=crawl_task_id)
        if preview_token != self._preview_token(snapshot, records, career_type_id, scope_type, crawl_task_id):
            raise ValueError("预览确认已失效，请重新预览")
        with self.connect() as conn:
            task_id = int(conn.execute("INSERT INTO cleaning_tasks (career_type_id, crawl_task_id, scope_type, rule_set_id, rule_snapshot_json, status, total_count) VALUES (?, ?, ?, ?, ?, 'running', ?)", (career_type_id, crawl_task_id, scope_type, rule_set_id, json.dumps(snapshot, ensure_ascii=False), len(records))).lastrowid)
            passed = rejected = errors = 0
            for row in records:
                record_id = row["job_career_record_id"]
                try:
                    result = apply_rule_set(row, snapshot["groups"], snapshot["rules"])
                    passed += int(result.outcome == "passed")
                    rejected += int(result.outcome == "rejected")
                    conn.execute("INSERT INTO cleaning_results (task_id, job_career_record_id, outcome, original_json, cleaned_json, failure_reasons_json, changes_json) VALUES (?, ?, ?, ?, ?, ?, ?)", (task_id, record_id, result.outcome, json.dumps(row, ensure_ascii=False), json.dumps(result.cleaned, ensure_ascii=False), json.dumps(result.failure_reasons, ensure_ascii=False), json.dumps(result.changes, ensure_ascii=False)))
                    conn.execute("UPDATE job_career_records SET rule_status = ?, ai_status = 'not_started', cleaned_json = ?, failure_reasons_json = ?, latest_cleaning_task_id = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (result.outcome, json.dumps(result.cleaned, ensure_ascii=False), json.dumps(result.failure_reasons, ensure_ascii=False), task_id, record_id))
                    self._sync_final(conn, record_id, accepted_via="rule")
                except Exception as exc:
                    errors += 1
                    reason = [{"rule_name": "系统处理", "field": "system", "field_label": "系统", "actual_value": None, "expected_value": None, "message": f"规则处理异常：{exc}"}]
                    conn.execute("UPDATE job_career_records SET rule_status = 'error', failure_reasons_json = ?, latest_cleaning_task_id = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (json.dumps(reason, ensure_ascii=False), task_id, record_id))
            conn.execute("UPDATE cleaning_tasks SET status = 'succeeded', processed_count = ?, passed_count = ?, rejected_count = ?, error_count = ?, finished_at = CURRENT_TIMESTAMP WHERE id = ?", (len(records), passed, rejected, errors, task_id))
            return self._with_labels(dict(conn.execute("SELECT * FROM cleaning_tasks WHERE id = ?", (task_id,)).fetchone()))

    def list_tasks(self, career_type_id: int | None = None) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute("SELECT t.*, c.name AS career_type_name FROM cleaning_tasks t JOIN career_types c ON c.id=t.career_type_id WHERE (? IS NULL OR t.career_type_id=?) ORDER BY t.id DESC", (career_type_id, career_type_id))
            return [self._with_labels(dict(row)) for row in rows]

    def get_task(self, task_id: int) -> dict:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM cleaning_tasks WHERE id = ?", (task_id,)).fetchone()
            if not row: raise KeyError(task_id)
            return self._with_labels(dict(row))

    def list_records(self, career_type_id: int | None = None, rule_status: str | None = None, ai_status: str | None = None) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute("SELECT r.*, j.title, j.company, j.salary, j.city, c.name AS career_type_name FROM job_career_records r JOIN jobs j ON j.id=r.raw_job_id JOIN career_types c ON c.id=r.career_type_id WHERE (? IS NULL OR r.career_type_id=?) AND (? IS NULL OR r.rule_status=?) AND (? IS NULL OR r.ai_status=?) ORDER BY r.id DESC", (career_type_id, career_type_id, rule_status, rule_status, ai_status, ai_status))
            result = []
            for row in rows:
                item = self._with_labels(dict(row))
                item["cleaned"] = json.loads(item.pop("cleaned_json") or "{}")
                item["failure_reasons"] = json.loads(item.pop("failure_reasons_json") or "[]")
                item["ai_reasons"] = json.loads(item.pop("ai_reasons_json") or "[]")
                item["ai_risks"] = json.loads(item.pop("ai_risks_json") or "[]")
                result.append(item)
            return result

    def list_results(self, task_id: int) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute("SELECT x.*, j.title, j.company FROM cleaning_results x JOIN job_career_records r ON r.id=x.job_career_record_id JOIN jobs j ON j.id=r.raw_job_id WHERE x.task_id=? ORDER BY x.id", (task_id,))
            result=[]
            for row in rows:
                item=dict(row); item["outcome_label"]=self.status_label(item["outcome"]); item["failure_reasons"]=json.loads(item.pop("failure_reasons_json") or "[]"); item["changes"]=json.loads(item.pop("changes_json") or "[]"); result.append(item)
            return result

    def review_record(self, record_id: int, *, round_name: str, decision: str, edited_fields: dict[str, Any] | None = None, note: str = "") -> dict:
        if round_name not in {"rule", "ai"}: raise ValueError("复审轮次只能是第一轮或第二轮")
        if decision not in {"approve", "reject"}: raise ValueError("复审决定只能是通过或不通过")
        edited_fields = edited_fields or {}
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM job_career_records WHERE id=?", (record_id,)).fetchone()
            if not row: raise KeyError(record_id)
            column = "rule_status" if round_name == "rule" else "ai_status"
            previous = row[column]
            new_status = "passed" if decision == "approve" else "rejected"
            cleaned = json.loads(row["cleaned_json"] or "{}")
            cleaned.update(edited_fields)
            conn.execute(f"UPDATE job_career_records SET {column}=?, cleaned_json=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (new_status, json.dumps(cleaned, ensure_ascii=False), record_id))
            conn.execute("INSERT INTO job_review_events (job_career_record_id, round_name, previous_status, new_status, edited_fields_json, note) VALUES (?, ?, ?, ?, ?, ?)", (record_id, round_name, previous, new_status, json.dumps(edited_fields, ensure_ascii=False), note.strip()))
            self._sync_final(conn, record_id, accepted_via="manual")
        return next(item for item in self.list_records() if item["id"] == record_id)

    def create_ai_profile(self, *, name: str, career_type_id: int, target_role: str, focus: list[str], blockers: list[str], pass_score: int, min_confidence: float, model: str = "") -> dict:
        with self.connect() as conn:
            cursor = conn.execute("INSERT INTO ai_cleaning_profiles (career_type_id, name, target_role, focus_json, blockers_json, pass_score, min_confidence, model) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (career_type_id, name.strip(), target_role.strip(), json.dumps(focus, ensure_ascii=False), json.dumps(blockers, ensure_ascii=False), pass_score, min_confidence, model.strip()))
            return dict(conn.execute("SELECT * FROM ai_cleaning_profiles WHERE id=?", (cursor.lastrowid,)).fetchone())

    def list_ai_profiles(self, career_type_id: int | None = None) -> list[dict]:
        with self.connect() as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM ai_cleaning_profiles WHERE (? IS NULL OR career_type_id=?) ORDER BY id DESC", (career_type_id, career_type_id))]

    def ai_preview(self, cleaning_task_id: int, profile_id: int) -> dict:
        with self.connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM cleaning_results x JOIN job_career_records r ON r.id=x.job_career_record_id WHERE x.task_id=? AND r.rule_status='passed'", (cleaning_task_id,)).fetchone()[0]
            profile = conn.execute("SELECT model FROM ai_cleaning_profiles WHERE id=?", (profile_id,)).fetchone()
            if not profile: raise KeyError(profile_id)
            return {"count": count, "model": profile["model"] or "系统默认模型", "estimated_tokens": count * 1200, "estimated_cost": round(count * 0.012, 2)}

    @staticmethod
    def _ai_error_message(exc: Exception) -> str:
        text = str(exc).lower()
        if isinstance(exc, TimeoutError) or "timeout" in text: return "AI调用超时"
        if "rate" in text or "limit" in text: return "AI服务请求过于频繁"
        if "json" in text or "format" in text: return "AI返回内容格式不正确"
        return "AI调用失败，请稍后重试"

    def run_ai_task(self, *, cleaning_task_id: int, profile_id: int, confirmed: bool, evaluator: Callable[..., dict], resume_id: int | None = None, resume_snapshot: str | None = None) -> dict:
        if not confirmed: raise ValueError("请先确认AI调用数量和预计费用")
        with self.connect() as conn:
            profile_row = conn.execute("SELECT * FROM ai_cleaning_profiles WHERE id=?", (profile_id,)).fetchone()
            task_row = conn.execute("SELECT * FROM cleaning_tasks WHERE id=?", (cleaning_task_id,)).fetchone()
            if not profile_row or not task_row: raise KeyError(profile_id if not profile_row else cleaning_task_id)
            profile = dict(profile_row); profile["focus"] = json.loads(profile["focus_json"]); profile["blockers"] = json.loads(profile["blockers_json"])
            rows = list(conn.execute("SELECT r.* FROM cleaning_results x JOIN job_career_records r ON r.id=x.job_career_record_id WHERE x.task_id=? AND r.rule_status='passed' ORDER BY r.id", (cleaning_task_id,)))
            ai_task_id = int(conn.execute("INSERT INTO ai_cleaning_tasks (cleaning_task_id, profile_id, profile_snapshot_json, resume_id, resume_snapshot, status, total_count) VALUES (?, ?, ?, ?, ?, 'running', ?)", (cleaning_task_id, profile_id, json.dumps(profile, ensure_ascii=False), resume_id, resume_snapshot, len(rows))).lastrowid)
            passed = rejected = errors = prompt_tokens = completion_tokens = 0
            for record in rows:
                record_id = record["id"]
                job = json.loads(record["cleaned_json"] or "{}")
                try:
                    result = evaluator(job=job, profile=profile, resume=resume_snapshot)
                    model_pass = result.get("decision") == "pass" and int(result.get("score", 0)) >= profile["pass_score"] and float(result.get("confidence", 0)) >= profile["min_confidence"]
                    status = "passed" if model_pass else "rejected"
                    passed += int(model_pass); rejected += int(not model_pass)
                    prompt_tokens += int(result.get("prompt_tokens", 0)); completion_tokens += int(result.get("completion_tokens", 0))
                    conn.execute("INSERT INTO ai_cleaning_results (ai_task_id, job_career_record_id, score, confidence, decision, summary, reasons_json, risks_json, blocked_signals_json, raw_response, prompt_tokens, completion_tokens) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (ai_task_id, record_id, result.get("score"), result.get("confidence"), status, result.get("summary"), json.dumps(result.get("reasons", []), ensure_ascii=False), json.dumps(result.get("risks", []), ensure_ascii=False), json.dumps(result.get("blocked_signals", []), ensure_ascii=False), result.get("raw_response"), result.get("prompt_tokens", 0), result.get("completion_tokens", 0)))
                    conn.execute("UPDATE job_career_records SET ai_status=?, ai_score=?, ai_confidence=?, ai_summary=?, ai_reasons_json=?, ai_risks_json=?, latest_ai_task_id=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (status, result.get("score"), result.get("confidence"), result.get("summary"), json.dumps(result.get("reasons", []), ensure_ascii=False), json.dumps(result.get("risks", []), ensure_ascii=False), ai_task_id, record_id))
                    self._sync_final(conn, record_id, accepted_via="ai")
                except Exception as exc:
                    errors += 1
                    message = self._ai_error_message(exc)
                    conn.execute("INSERT INTO ai_cleaning_results (ai_task_id, job_career_record_id, decision, error_message) VALUES (?, ?, 'error', ?)", (ai_task_id, record_id, message))
                    conn.execute("UPDATE job_career_records SET ai_status='error', ai_summary=?, latest_ai_task_id=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (message, ai_task_id, record_id))
                    self._sync_final(conn, record_id, accepted_via="manual")
            conn.execute("UPDATE ai_cleaning_tasks SET status='succeeded', processed_count=?, passed_count=?, rejected_count=?, error_count=?, prompt_tokens=?, completion_tokens=?, finished_at=CURRENT_TIMESTAMP WHERE id=?", (len(rows), passed, rejected, errors, prompt_tokens, completion_tokens, ai_task_id))
            return self._with_labels(dict(conn.execute("SELECT * FROM ai_cleaning_tasks WHERE id=?", (ai_task_id,)).fetchone()))

    # 兼容旧调用方；新页面统一使用 list_records/review_record。
    def list_reviews(self) -> list[dict]:
        return self.list_records()
