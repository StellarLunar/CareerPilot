import argparse
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"
CONFIRM_TEXT = "CLEAR_ALL"


def quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def list_user_tables(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        ORDER BY name
        """
    ).fetchall()
    return [row[0] for row in rows]


def create_backup(db_path: Path) -> Path:
    backup_dir = db_path.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = backup_dir / f"{db_path.stem}-before-clear-all-{timestamp}{db_path.suffix}"
    shutil.copy2(db_path, backup_path)
    return backup_path


def clear_database_data(db_path: str | Path = DEFAULT_DB_PATH) -> Path:
    path = Path(db_path)
    if not path.exists():
        raise FileNotFoundError(f"数据库不存在：{path}")

    backup_path = create_backup(path)
    with sqlite3.connect(path) as conn:
        conn.execute("PRAGMA foreign_keys = OFF")
        tables = list_user_tables(conn)
        for table in tables:
            conn.execute(f"DELETE FROM {quote_identifier(table)}")
        if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='sqlite_sequence'").fetchone():
            conn.execute("DELETE FROM sqlite_sequence")
        conn.commit()
        conn.execute("PRAGMA foreign_keys = ON")
    return backup_path


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="备份并清空 CareerPilot SQLite 数据库中的全部表数据，保留表结构。")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="SQLite 数据库路径，默认使用 data/career_pilot.db")
    parser.add_argument("--confirm", required=True, help=f"安全确认参数，必须填写 {CONFIRM_TEXT}")
    args = parser.parse_args()

    if args.confirm != CONFIRM_TEXT:
        raise SystemExit(f"拒绝执行：--confirm 必须填写 {CONFIRM_TEXT}")

    backup_path = clear_database_data(args.db)
    print("数据库全部表数据已清空，表结构已保留。")
    print(f"备份文件：{backup_path}")


if __name__ == "__main__":
    main()
