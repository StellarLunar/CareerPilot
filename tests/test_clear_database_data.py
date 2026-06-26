import sqlite3

from scripts.clear_database_data import clear_database_data


def test_clear_database_data_backs_up_clears_every_table_and_keeps_schema(tmp_path):
    db_path = tmp_path / "career.db"
    with sqlite3.connect(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE jobs (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT);
            CREATE TABLE boss_cookie_records (id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT);
            CREATE TABLE cleaned_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                raw_job_id INTEGER NOT NULL,
                FOREIGN KEY (raw_job_id) REFERENCES jobs(id)
            );
            INSERT INTO jobs (title) VALUES ('测试岗位');
            INSERT INTO boss_cookie_records (source) VALUES ('测试 Cookie');
            INSERT INTO cleaned_jobs (raw_job_id) VALUES (1);
            """
        )

    backup_path = clear_database_data(db_path)

    assert backup_path.exists()
    with sqlite3.connect(db_path) as conn:
        for table in ["jobs", "boss_cookie_records", "cleaned_jobs"]:
            assert conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0] == 0
        assert conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='jobs'").fetchone()
        conn.execute("INSERT INTO jobs (title) VALUES ('重新开始')")
        assert conn.execute("SELECT id FROM jobs").fetchone()[0] == 1
