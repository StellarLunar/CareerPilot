import sqlite3
from pathlib import Path

from fastapi import HTTPException


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"


def get_db_connection() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise HTTPException(status_code=500, detail=f"数据库不存在：{DB_PATH}")
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    expose_cleaned_jobs_as_jobs(conn)
    return conn


def row_to_dict(row: sqlite3.Row) -> dict:
    return dict(row)


def expose_cleaned_jobs_as_jobs(conn: sqlite3.Connection) -> None:
    """让现有岗位业务接口只读取最终岗位表，同时保持原有查询名称兼容。"""
    exists = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='cleaned_jobs'").fetchone()
    if not exists:
        return
    conn.executescript(
        """
        DROP VIEW IF EXISTS temp.jobs;
        CREATE TEMP VIEW jobs AS SELECT * FROM main.cleaned_jobs;
        CREATE TEMP TRIGGER jobs_business_update
        INSTEAD OF UPDATE ON jobs
        BEGIN
            UPDATE cleaned_jobs
            SET review_status = NEW.review_status,
                application_status = NEW.application_status,
                applied_at = NEW.applied_at,
                notes = NEW.notes,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = OLD.id;
        END;
        """
    )
