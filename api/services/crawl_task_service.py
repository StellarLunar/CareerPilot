import sqlite3
import threading
from datetime import datetime
from pathlib import Path
from typing import Callable

from api.services.cookie_service import load_active_cookies
from boss.cities import get_city_code
from boss.scraper import crawl_boss_jobs
from core.db import init_db


ACTIVE_STATUSES = {"pending", "running", "pausing", "paused", "stopping"}
STATUS_LABELS = {
    "pending": "等待开始", "running": "抓取中", "pausing": "正在暂停",
    "paused": "已暂停", "stopping": "正在停止", "stopped": "已停止",
    "succeeded": "已完成", "failed": "执行失败",
}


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
                    if status == "pausing": self.service._set_status(self.task_id, "paused")
                    condition.wait(timeout=.25)
                    continue
                if status == "stopped": raise InterruptedError("抓取任务已停止")
                return

    def sleep(self, seconds: float) -> None:
        remaining = max(0.0, seconds)
        while remaining > 0:
            self.checkpoint()
            wait = min(.25, remaining)
            threading.Event().wait(wait)
            remaining -= wait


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
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS career_types (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE,
                    description TEXT NOT NULL DEFAULT '', enabled INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS crawl_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, career_type_id INTEGER NOT NULL,
                    batch_name TEXT NOT NULL, source TEXT NOT NULL DEFAULT 'boss', keyword TEXT NOT NULL,
                    city TEXT NOT NULL, city_code TEXT, limit_count INTEGER NOT NULL, status TEXT NOT NULL,
                    processed_count INTEGER NOT NULL DEFAULT 0, inserted_count INTEGER NOT NULL DEFAULT 0,
                    duplicate_count INTEGER NOT NULL DEFAULT 0, skipped_count INTEGER NOT NULL DEFAULT 0,
                    current_job_title TEXT, error_message TEXT, created_at TEXT NOT NULL,
                    started_at TEXT, finished_at TEXT, updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS job_career_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, raw_job_id INTEGER NOT NULL,
                    career_type_id INTEGER NOT NULL, latest_crawl_task_id INTEGER,
                    rule_status TEXT NOT NULL DEFAULT 'unprocessed', ai_status TEXT NOT NULL DEFAULT 'not_started',
                    cleaned_json TEXT, failure_reasons_json TEXT NOT NULL DEFAULT '[]',
                    ai_score INTEGER, ai_confidence REAL, ai_summary TEXT,
                    ai_reasons_json TEXT NOT NULL DEFAULT '[]', ai_risks_json TEXT NOT NULL DEFAULT '[]',
                    latest_cleaning_task_id INTEGER, latest_ai_task_id INTEGER,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(raw_job_id, career_type_id)
                );
                CREATE TABLE IF NOT EXISTS crawl_task_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, task_id INTEGER NOT NULL, level TEXT NOT NULL,
                    event TEXT NOT NULL, message TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS crawl_task_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, task_id INTEGER NOT NULL, job_id INTEGER,
                    source_job_id TEXT, title TEXT, company TEXT, salary TEXT, city TEXT,
                    outcome TEXT NOT NULL, message TEXT, created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_crawl_logs_task ON crawl_task_logs(task_id, id);
                CREATE INDEX IF NOT EXISTS idx_crawl_results_task ON crawl_task_results(task_id, id);
            """)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=5)
        conn.row_factory = sqlite3.Row
        return conn

    def _condition_for(self, task_id: int) -> threading.Condition:
        with self._conditions_lock:
            return self._conditions.setdefault(task_id, threading.Condition())

    def control_for(self, task_id: int) -> TaskControl:
        return TaskControl(self, task_id)

    def create_task(self, *, keyword: str, city: str, limit: int, career_type_id: int) -> dict:
        timestamp = now_text()
        with self._connect() as conn:
            career = conn.execute("SELECT * FROM career_types WHERE id=? AND enabled=1", (career_type_id,)).fetchone()
            if not career: raise ValueError("职业类型不存在或已停用")
            placeholders = ",".join("?" for _ in ACTIVE_STATUSES)
            if conn.execute(f"SELECT id FROM crawl_tasks WHERE status IN ({placeholders}) LIMIT 1", tuple(ACTIVE_STATUSES)).fetchone():
                raise TaskConflictError("已有抓取任务正在运行或暂停")
            batch_name = f"{timestamp} · {career['name']}"
            task_id = conn.execute(
                "INSERT INTO crawl_tasks (career_type_id,batch_name,keyword,city,limit_count,status,created_at,updated_at) VALUES (?,?,?,?,?,'pending',?,?)",
                (career_type_id, batch_name, keyword.strip(), city.strip(), limit, timestamp, timestamp),
            ).lastrowid
        self.add_log(task_id, "info", "created", "抓取任务已创建")
        return self.get_task(task_id)

    def _task_dict(self, row: sqlite3.Row) -> dict:
        item = dict(row); item["limit"] = item.pop("limit_count"); item["status_label"] = STATUS_LABELS.get(item["status"], "未知状态")
        return item

    def get_task(self, task_id: int) -> dict:
        with self._connect() as conn:
            row = conn.execute("SELECT t.*,c.name AS career_type_name FROM crawl_tasks t JOIN career_types c ON c.id=t.career_type_id WHERE t.id=?", (task_id,)).fetchone()
            if not row: raise KeyError(task_id)
            return self._task_dict(row)

    def list_tasks(self, limit: int = 10) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute("SELECT t.*,c.name AS career_type_name FROM crawl_tasks t JOIN career_types c ON c.id=t.career_type_id ORDER BY t.id DESC LIMIT ?", (limit,)).fetchall()
            return [self._task_dict(row) for row in rows]

    def _set_status(self, task_id: int, status: str, *, error: str | None = None, finished: bool = False) -> None:
        stamp=now_text()
        with self._connect() as conn:
            conn.execute("UPDATE crawl_tasks SET status=?,error_message=COALESCE(?,error_message),finished_at=CASE WHEN ? THEN ? ELSE finished_at END,updated_at=? WHERE id=?", (status,error,int(finished),stamp,stamp,task_id))

    def add_log(self, task_id: int, level: str, event: str, message: str) -> None:
        with self._connect() as conn:
            conn.execute("INSERT INTO crawl_task_logs (task_id,level,event,message,created_at) VALUES (?,?,?,?,?)", (task_id,level,event,message,now_text()))

    def list_logs(self, task_id: int, after_id: int = 0) -> list[dict]:
        with self._connect() as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM crawl_task_logs WHERE task_id=? AND id>? ORDER BY id", (task_id,after_id))]

    def list_results(self, task_id: int, after_id: int = 0) -> list[dict]:
        with self._connect() as conn:
            rows=[]
            labels={"inserted":"新增","duplicate":"重复","skipped":"已跳过"}
            for row in conn.execute("SELECT * FROM crawl_task_results WHERE task_id=? AND id>? ORDER BY id", (task_id,after_id)):
                item=dict(row); item["outcome_label"]=labels.get(item["outcome"],"未知结果"); rows.append(item)
            return rows

    def _save_job_result(self, task_id: int, job: dict, index: int, total: int) -> None:
        with self._connect() as conn:
            cursor=conn.execute("INSERT OR IGNORE INTO jobs (source,source_job_id,title,company,salary,city,experience,education,company_size,industry,description,job_url) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", (job.get("source","boss"),job.get("source_job_id",""),job.get("title",""),job.get("company"),job.get("salary"),job.get("city"),job.get("experience"),job.get("education"),job.get("company_size"),job.get("industry"),job.get("description"),job.get("job_url")))
            outcome="inserted" if cursor.rowcount>0 else "duplicate"
            job_row=conn.execute("SELECT id FROM jobs WHERE source=? AND source_job_id=?", (job.get("source","boss"),job.get("source_job_id",""))).fetchone()
            task=conn.execute("SELECT career_type_id FROM crawl_tasks WHERE id=?",(task_id,)).fetchone()
            if job_row and task:
                conn.execute("INSERT INTO job_career_records (raw_job_id,career_type_id,latest_crawl_task_id) VALUES (?,?,?) ON CONFLICT(raw_job_id,career_type_id) DO UPDATE SET latest_crawl_task_id=excluded.latest_crawl_task_id,updated_at=CURRENT_TIMESTAMP", (job_row["id"],task["career_type_id"],task_id))
            conn.execute("INSERT INTO crawl_task_results (task_id,job_id,source_job_id,title,company,salary,city,outcome,created_at) VALUES (?,?,?,?,?,?,?,?,?)", (task_id,job_row["id"] if job_row else None,job.get("source_job_id"),job.get("title"),job.get("company"),job.get("salary"),job.get("city"),outcome,now_text()))
            conn.execute("UPDATE crawl_tasks SET processed_count=processed_count+1,inserted_count=inserted_count+?,duplicate_count=duplicate_count+?,current_job_title=?,updated_at=? WHERE id=?", (int(outcome=="inserted"),int(outcome=="duplicate"),job.get("title"),now_text(),task_id))
        self.add_log(task_id,"info",outcome,f"{job.get('title','未知岗位')}：{'新增岗位' if outcome=='inserted' else '重复岗位'}")

    def _record_skip(self, task_id: int, title: str, message: str) -> None:
        with self._connect() as conn:
            conn.execute("INSERT INTO crawl_task_results (task_id,title,outcome,message,created_at) VALUES (?,?,'skipped',?,?)",(task_id,title,message,now_text()))
            conn.execute("UPDATE crawl_tasks SET processed_count=processed_count+1,skipped_count=skipped_count+1,current_job_title=?,updated_at=? WHERE id=?",(title,now_text(),task_id))
        self.add_log(task_id,"warning","skipped",f"{title}：{message}")

    def load_cookies(self) -> list[dict]: return load_active_cookies()[0]
    def resolve_city_code(self, city: str) -> str: return get_city_code(city)

    def run_task(self, task_id: int) -> None:
        task=self.get_task(task_id); stamp=now_text()
        with self._connect() as conn: conn.execute("UPDATE crawl_tasks SET status='running',started_at=?,updated_at=? WHERE id=?",(stamp,stamp,task_id))
        self.add_log(task_id,"info","started","抓取任务开始运行")
        control=self.control_for(task_id)
        try:
            city_code=self.resolve_city_code(task["city"]); cookies=self.load_cookies()
            with self._connect() as conn: conn.execute("UPDATE crawl_tasks SET city_code=? WHERE id=?",(city_code,task_id))
            self.crawl_func(cookie_path=None,cookies=cookies,keyword=task["keyword"],city_code=city_code,limit=task["limit"],control=control,on_job=lambda job,index,total:self._save_job_result(task_id,job,index,total),on_log=lambda level,event,message:self.add_log(task_id,level,event,message),on_skip=lambda title,message:self._record_skip(task_id,title,message))
            control.checkpoint(); self._set_status(task_id,"succeeded",finished=True); self.add_log(task_id,"info","succeeded","抓取任务已完成")
        except InterruptedError:
            if self.get_task(task_id)["status"]!="stopped": self._set_status(task_id,"stopped",finished=True)
            self.add_log(task_id,"warning","stopped","抓取任务已停止")
        except Exception as exc:
            self._set_status(task_id,"failed",error=str(exc),finished=True); self.add_log(task_id,"error","failed",f"抓取任务失败：{exc}")

    def start_task(self, task_id: int) -> None:
        threading.Thread(target=self.run_task,args=(task_id,),daemon=True,name=f"crawl-{task_id}").start()

    def request_pause(self, task_id: int) -> dict:
        if self.get_task(task_id)["status"] not in {"pending","running"}: raise InvalidTaskStateError("当前任务状态不能暂停")
        self._set_status(task_id,"pausing"); return self.get_task(task_id)

    def request_resume(self, task_id: int) -> dict:
        if self.get_task(task_id)["status"] not in {"pausing","paused"}: raise InvalidTaskStateError("当前任务状态不能继续")
        self._set_status(task_id,"running")
        with self._condition_for(task_id): self._condition_for(task_id).notify_all()
        return self.get_task(task_id)

    def request_stop(self, task_id: int) -> dict:
        if self.get_task(task_id)["status"] not in ACTIVE_STATUSES: raise InvalidTaskStateError("当前任务状态不能停止")
        self._set_status(task_id,"stopping")
        with self._condition_for(task_id): self._condition_for(task_id).notify_all()
        return self.get_task(task_id)

    def fail_interrupted_tasks(self) -> int:
        placeholders=",".join("?" for _ in ACTIVE_STATUSES)
        with self._connect() as conn:
            return conn.execute(f"UPDATE crawl_tasks SET status='failed',error_message=?,finished_at=?,updated_at=? WHERE status IN ({placeholders})",("后端重启导致任务中断",now_text(),now_text(),*ACTIVE_STATUSES)).rowcount
