import sqlite3
import threading
from datetime import datetime
from pathlib import Path
from typing import Callable

from boss.cities import get_city_code
from boss.scraper import crawl_boss_jobs
from core.db import init_db

from api.services.cookie_service import load_active_cookies


ACTIVE_STATUSES = {"pending", "running", "pausing", "paused", "stopping"}


class TaskConflictError(Exception):
    pass


class InvalidTaskStateError(Exception):
    pass


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class TaskControl:
    def __init__(self, service: "CrawlTaskService", task_id: int):
        self.service = service
        self.task_id = task_id

    def checkpoint(self) -> None:
        condition = self.service._condition_for(self.task_id)
        with condition:
            while True:
                status = self.service.get_task(self.task_id)["status"]
                if status == "stopping":
                    self.service._set_status(self.task_id, "stopped", finished=True)
                    condition.notify_all()
                    raise InterruptedError("抓取任务已停止")
                if status in {"pausing", "paused"}:
                    if status == "pausing":
                        self.service._set_status(self.task_id, "paused")
                    condition.wait(timeout=0.25)
                    continue
                if status == "stopped":
                    raise InterruptedError("抓取任务已停止")
                return

    def sleep(self, seconds: float) -> None:
        remaining = max(0.0, seconds)
        while remaining > 0:
            self.checkpoint()
            slice_seconds = min(0.25, remaining)
            threading.Event().wait(slice_seconds)
            remaining -= slice_seconds


class CrawlTaskService:
    def __init__(self, db_path: str | Path | None = None, crawl_func: Callable | None = None):
        if db_path is None:
            from api import db as api_db
            db_path = api_db.DB_PATH
        self.db_path = Path(db_path)
        self.crawl_func = crawl_func or crawl_boss_jobs
        self._conditions: dict[int, threading.Condition] = {}
        self._conditions_lock = threading.Lock()

    def ensure_schema(self) -> None:
        init_db(str(self.db_path))
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS crawl_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source TEXT NOT NULL DEFAULT 'boss',
                    keyword TEXT NOT NULL,
                    city TEXT NOT NULL,
                    city_code TEXT,
                    limit_count INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    processed_count INTEGER NOT NULL DEFAULT 0,
                    inserted_count INTEGER NOT NULL DEFAULT 0,
                    duplicate_count INTEGER NOT NULL DEFAULT 0,
                    skipped_count INTEGER NOT NULL DEFAULT 0,
                    current_job_title TEXT,
                    error_message TEXT,
                    created_at TEXT NOT NULL,
                    started_at TEXT,
                    finished_at TEXT,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS crawl_task_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL,
                    level TEXT NOT NULL,
                    event TEXT NOT NULL,
                    message TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS crawl_task_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL,
                    job_id INTEGER,
                    source_job_id TEXT,
                    title TEXT,
                    company TEXT,
                    salary TEXT,
                    city TEXT,
                    outcome TEXT NOT NULL,
                    message TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_crawl_logs_task ON crawl_task_logs(task_id, id);
                CREATE INDEX IF NOT EXISTS idx_crawl_results_task ON crawl_task_results(task_id, id);
                """
            )

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=5)
        conn.row_factory = sqlite3.Row
        return conn

    def _condition_for(self, task_id: int) -> threading.Condition:
        with self._conditions_lock:
            return self._conditions.setdefault(task_id, threading.Condition())

    def control_for(self, task_id: int) -> TaskControl:
        return TaskControl(self, task_id)

    def create_task(self, *, keyword: str, city: str, limit: int) -> dict:
        timestamp = now_text()
        with self._connect() as conn:
            placeholders = ",".join("?" for _ in ACTIVE_STATUSES)
            active = conn.execute(
                f"SELECT id FROM crawl_tasks WHERE status IN ({placeholders}) LIMIT 1",
                tuple(ACTIVE_STATUSES),
            ).fetchone()
            if active:
                raise TaskConflictError("已有抓取任务正在运行或暂停")
            cursor = conn.execute(
                "INSERT INTO crawl_tasks (keyword, city, limit_count, status, created_at, updated_at) "
                "VALUES (?, ?, ?, 'pending', ?, ?)",
                (keyword.strip(), city.strip(), limit, timestamp, timestamp),
            )
            task_id = cursor.lastrowid
        self.add_log(task_id, "info", "created", "抓取任务已创建")
        return self.get_task(task_id)

    def get_task(self, task_id: int) -> dict:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM crawl_tasks WHERE id = ?", (task_id,)).fetchone()
            if row is None:
                raise KeyError(task_id)
            result = dict(row)
            result["limit"] = result.pop("limit_count")
            return result

    def list_tasks(self, limit: int = 10) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM crawl_tasks ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["limit"] = item.pop("limit_count")
            items.append(item)
        return items

    def _set_status(self, task_id: int, status: str, *, error: str | None = None, finished: bool = False) -> None:
        timestamp = now_text()
        with self._connect() as conn:
            conn.execute(
                "UPDATE crawl_tasks SET status = ?, error_message = COALESCE(?, error_message), "
                "finished_at = CASE WHEN ? THEN ? ELSE finished_at END, updated_at = ? WHERE id = ?",
                (status, error, int(finished), timestamp, timestamp, task_id),
            )

    def add_log(self, task_id: int, level: str, event: str, message: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO crawl_task_logs (task_id, level, event, message, created_at) VALUES (?, ?, ?, ?, ?)",
                (task_id, level, event, message, now_text()),
            )

    def list_logs(self, task_id: int, after_id: int = 0) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM crawl_task_logs WHERE task_id = ? AND id > ? ORDER BY id",
                (task_id, after_id),
            ).fetchall()
            return [dict(row) for row in rows]

    def list_results(self, task_id: int, after_id: int = 0) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM crawl_task_results WHERE task_id = ? AND id > ? ORDER BY id",
                (task_id, after_id),
            ).fetchall()
            return [dict(row) for row in rows]

    def _save_job_result(self, task_id: int, job: dict, index: int, total: int) -> None:
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO jobs (
                    source, source_job_id, title, company, salary, city, experience,
                    education, company_size, industry, description, job_url
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job.get("source", "boss"), job.get("source_job_id", ""), job.get("title", ""),
                    job.get("company"), job.get("salary"), job.get("city"), job.get("experience"),
                    job.get("education"), job.get("company_size"), job.get("industry"),
                    job.get("description"), job.get("job_url"),
                ),
            )
            outcome = "inserted" if cursor.rowcount > 0 else "duplicate"
            job_row = conn.execute(
                "SELECT id FROM jobs WHERE source = ? AND source_job_id = ?",
                (job.get("source", "boss"), job.get("source_job_id", "")),
            ).fetchone()
            conn.execute(
                "INSERT INTO crawl_task_results (task_id, job_id, source_job_id, title, company, salary, city, outcome, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (task_id, job_row["id"] if job_row else None, job.get("source_job_id"), job.get("title"),
                 job.get("company"), job.get("salary"), job.get("city"), outcome, now_text()),
            )
            conn.execute(
                "UPDATE crawl_tasks SET processed_count = processed_count + 1, "
                "inserted_count = inserted_count + ?, duplicate_count = duplicate_count + ?, "
                "current_job_title = ?, updated_at = ? WHERE id = ?",
                (int(outcome == "inserted"), int(outcome == "duplicate"), job.get("title"), now_text(), task_id),
            )
        self.add_log(task_id, "info", outcome, f"{job.get('title', '未知岗位')}：{outcome}")

    def _record_skip(self, task_id: int, title: str, message: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO crawl_task_results (task_id, title, outcome, message, created_at) VALUES (?, ?, 'skipped', ?, ?)",
                (task_id, title, message, now_text()),
            )
            conn.execute(
                "UPDATE crawl_tasks SET processed_count = processed_count + 1, skipped_count = skipped_count + 1, "
                "current_job_title = ?, updated_at = ? WHERE id = ?",
                (title, now_text(), task_id),
            )
        self.add_log(task_id, "warning", "skipped", f"{title}：{message}")

    def load_cookies(self) -> list[dict]:
        return load_active_cookies()[0]

    def resolve_city_code(self, city: str) -> str:
        return get_city_code(city)

    def run_task(self, task_id: int) -> None:
        task = self.get_task(task_id)
        timestamp = now_text()
        with self._connect() as conn:
            conn.execute(
                "UPDATE crawl_tasks SET status = 'running', started_at = ?, updated_at = ? WHERE id = ?",
                (timestamp, timestamp, task_id),
            )
        self.add_log(task_id, "info", "started", "抓取任务开始运行")
        control = self.control_for(task_id)
        try:
            city_code = self.resolve_city_code(task["city"])
            cookies = self.load_cookies()
            with self._connect() as conn:
                conn.execute("UPDATE crawl_tasks SET city_code = ? WHERE id = ?", (city_code, task_id))
            self.crawl_func(
                cookie_path=None,
                cookies=cookies,
                keyword=task["keyword"],
                city_code=city_code,
                limit=task["limit"],
                control=control,
                on_job=lambda job, index, total: self._save_job_result(task_id, job, index, total),
                on_log=lambda level, event, message: self.add_log(task_id, level, event, message),
                on_skip=lambda title, message: self._record_skip(task_id, title, message),
            )
            control.checkpoint()
            self._set_status(task_id, "succeeded", finished=True)
            self.add_log(task_id, "info", "succeeded", "抓取任务已完成")
        except InterruptedError:
            if self.get_task(task_id)["status"] != "stopped":
                self._set_status(task_id, "stopped", finished=True)
            self.add_log(task_id, "warning", "stopped", "抓取任务已停止")
        except Exception as exc:
            self._set_status(task_id, "failed", error=str(exc), finished=True)
            self.add_log(task_id, "error", "failed", f"抓取任务失败: {exc}")

    def start_task(self, task_id: int) -> None:
        threading.Thread(target=self.run_task, args=(task_id,), daemon=True, name=f"crawl-{task_id}").start()

    def request_pause(self, task_id: int) -> dict:
        task = self.get_task(task_id)
        if task["status"] not in {"pending", "running"}:
            raise InvalidTaskStateError("当前任务状态不能暂停")
        self._set_status(task_id, "pausing")
        return self.get_task(task_id)

    def request_resume(self, task_id: int) -> dict:
        task = self.get_task(task_id)
        if task["status"] not in {"pausing", "paused"}:
            raise InvalidTaskStateError("当前任务状态不能继续")
        self._set_status(task_id, "running")
        condition = self._condition_for(task_id)
        with condition:
            condition.notify_all()
        return self.get_task(task_id)

    def request_stop(self, task_id: int) -> dict:
        task = self.get_task(task_id)
        if task["status"] not in ACTIVE_STATUSES:
            raise InvalidTaskStateError("当前任务状态不能停止")
        self._set_status(task_id, "stopping")
        condition = self._condition_for(task_id)
        with condition:
            condition.notify_all()
        return self.get_task(task_id)

    def fail_interrupted_tasks(self) -> int:
        placeholders = ",".join("?" for _ in ACTIVE_STATUSES)
        with self._connect() as conn:
            cursor = conn.execute(
                f"UPDATE crawl_tasks SET status = 'failed', error_message = ?, finished_at = ?, updated_at = ? "
                f"WHERE status IN ({placeholders})",
                ("后端重启导致任务中断", now_text(), now_text(), *ACTIVE_STATUSES),
            )
            return cursor.rowcount
