import argparse
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"
REBUILD_TABLES = {
    "career_types", "crawl_tasks", "crawl_task_logs", "crawl_task_results",
    "job_career_records", "cleaning_rule_sets", "cleaning_rule_groups", "cleaning_rules",
    "cleaning_tasks", "cleaning_results", "ai_cleaning_profiles", "ai_cleaning_tasks",
    "ai_cleaning_results", "cleaned_jobs", "job_review_events",
}


def reset_business_database(db_path: str | Path) -> Path:
    path = Path(db_path)
    if not path.exists():
        raise FileNotFoundError(path)
    backup_dir = path.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = backup_dir / f"{path.stem}-before-cleaning-reset-{timestamp}{path.suffix}"
    shutil.copy2(path, backup_path)
    with sqlite3.connect(path) as conn:
        conn.execute("PRAGMA foreign_keys = OFF")
        tables = [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        for table in tables:
            safe_name = table.replace('"', '""')
            if table in REBUILD_TABLES:
                conn.execute(f'DROP TABLE "{safe_name}"')
            else:
                conn.execute(f'DELETE FROM "{safe_name}"')
        if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='sqlite_sequence'").fetchone():
            conn.execute("DELETE FROM sqlite_sequence")
    return backup_path


def main() -> None:
    parser = argparse.ArgumentParser(description="备份并清空 CareerPilot 全部业务测试数据")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--confirm", required=True, help="必须传入 RESET")
    args = parser.parse_args()
    if args.confirm != "RESET":
        raise SystemExit("拒绝执行：--confirm 必须是 RESET")
    backup = reset_business_database(args.db)
    print(f"业务数据已清空，备份位于：{backup}")


if __name__ == "__main__":
    main()
