import sqlite3

from scripts.reset_business_data import reset_business_database


def test_reset_business_database_backs_up_and_clears_rows_without_deleting_schema(tmp_path):
    db_path = tmp_path / "career.db"
    with sqlite3.connect(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE jobs (id INTEGER PRIMARY KEY, title TEXT);
            CREATE TABLE resumes (id INTEGER PRIMARY KEY, name TEXT);
            INSERT INTO jobs VALUES (1, '测试岗位');
            INSERT INTO resumes VALUES (1, '测试简历');
            """
        )

    backup_path = reset_business_database(db_path)

    assert backup_path.exists()
    with sqlite3.connect(db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM resumes").fetchone()[0] == 0

