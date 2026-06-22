import sqlite3

from fastapi.testclient import TestClient

from api.main import app
from api.routes import resumes as resumes_route


def connect_database(path):
    connection = sqlite3.connect(path, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    return connection


def prepare_database(tmp_path, monkeypatch):
    database_path = tmp_path / "resumes.db"
    connection = connect_database(database_path)
    connection.executescript(
        """
        CREATE TABLE jobs (
            id INTEGER PRIMARY KEY,
            title TEXT,
            company TEXT
        );

        CREATE TABLE resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            content TEXT NOT NULL,
            content_format TEXT NOT NULL DEFAULT 'markdown',
            status TEXT NOT NULL DEFAULT 'inactive',
            source TEXT NOT NULL DEFAULT 'manual',
            notes TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            parent_resume_id INTEGER,
            target_job_id INTEGER,
            resume_type TEXT,
            version_name TEXT
        );

        CREATE TABLE resume_job_matches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resume_id INTEGER NOT NULL,
            job_id INTEGER NOT NULL
        );

        CREATE TABLE job_apply_assists (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resume_id INTEGER,
            job_id INTEGER
        );

        INSERT INTO jobs (id, title, company)
        VALUES (9, '前端开发工程师', '示例科技');

        INSERT INTO resumes (
            id, name, content, status, source, notes,
            parent_resume_id, target_job_id, resume_type, version_name
        ) VALUES
            (1, '基础简历', '# 基础简历', 'active', 'manual', '主版本', NULL, NULL, 'base', '基础简历'),
            (2, '岗位定制简历', '# 定制简历', 'inactive', 'ai_generated', '岗位版本', 1, 9, 'job_custom', '岗位定制简历'),
            (3, '待删除定制简历', '# 待删除', 'inactive', 'manual', '旧版本', 1, 9, 'job_custom', '待删除定制简历'),
            (4, '独立基础简历', '# 独立版本', 'inactive', 'imported', NULL, NULL, NULL, 'base', '独立基础简历'),
            (5, '有子版本的基础简历', '# 父版本', 'inactive', 'manual', NULL, NULL, NULL, 'base', '有子版本的基础简历'),
            (6, '子版本', '# 子版本', 'inactive', 'manual', NULL, 5, 9, 'job_custom', '子版本');

        INSERT INTO resume_job_matches (resume_id, job_id) VALUES (3, 9);
        INSERT INTO job_apply_assists (resume_id, job_id) VALUES (3, 9);
        """
    )
    connection.commit()
    connection.close()

    monkeypatch.setattr(
        resumes_route,
        "get_db_connection",
        lambda: connect_database(database_path),
    )
    return database_path


def test_list_resumes_includes_target_job_metadata(tmp_path, monkeypatch):
    prepare_database(tmp_path, monkeypatch)

    response = TestClient(app).get("/api/resumes")

    assert response.status_code == 200
    custom_resume = next(item for item in response.json()["items"] if item["id"] == 2)
    assert custom_resume["target_job_title"] == "前端开发工程师"
    assert custom_resume["target_company"] == "示例科技"


def test_duplicate_resume_preserves_business_relationships(tmp_path, monkeypatch):
    database_path = prepare_database(tmp_path, monkeypatch)

    response = TestClient(app).post(
        "/api/resumes/2/duplicate",
        json={"name": "岗位定制简历 · v2"},
    )

    assert response.status_code == 200
    duplicated = response.json()
    assert duplicated["name"] == "岗位定制简历 · v2"
    assert duplicated["content"] == "# 定制简历"
    assert duplicated["status"] == "inactive"
    assert duplicated["source"] == "ai_generated"
    assert duplicated["notes"] == "岗位版本"
    assert duplicated["parent_resume_id"] == 1
    assert duplicated["target_job_id"] == 9
    assert duplicated["resume_type"] == "job_custom"
    assert duplicated["version_name"] == "岗位定制简历 · v2"

    connection = connect_database(database_path)
    row = connection.execute(
        "SELECT * FROM resumes WHERE id = ?",
        (duplicated["id"],),
    ).fetchone()
    connection.close()
    assert row is not None


def test_duplicate_resume_rejects_blank_name(tmp_path, monkeypatch):
    prepare_database(tmp_path, monkeypatch)

    response = TestClient(app).post(
        "/api/resumes/2/duplicate",
        json={"name": "   "},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "简历名称不能为空"


def test_duplicate_resume_returns_404_when_missing(tmp_path, monkeypatch):
    prepare_database(tmp_path, monkeypatch)

    response = TestClient(app).post(
        "/api/resumes/999/duplicate",
        json={"name": "不存在的副本"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "简历不存在: 999"


def test_delete_resume_cascades_related_records(tmp_path, monkeypatch):
    database_path = prepare_database(tmp_path, monkeypatch)

    response = TestClient(app).delete("/api/resumes/3")

    assert response.status_code == 200
    assert response.json() == {
        "deleted": True,
        "resume_id": 3,
        "deleted_match_count": 1,
        "deleted_assist_count": 1,
    }

    connection = connect_database(database_path)
    assert connection.execute("SELECT 1 FROM resumes WHERE id = 3").fetchone() is None
    assert connection.execute("SELECT 1 FROM resume_job_matches WHERE resume_id = 3").fetchone() is None
    assert connection.execute("SELECT 1 FROM job_apply_assists WHERE resume_id = 3").fetchone() is None
    connection.close()


def test_delete_resume_rolls_back_when_related_record_cleanup_fails(tmp_path, monkeypatch):
    database_path = prepare_database(tmp_path, monkeypatch)
    connection = connect_database(database_path)
    connection.execute(
        """
        CREATE TRIGGER fail_assist_delete
        BEFORE DELETE ON job_apply_assists
        WHEN OLD.resume_id = 3
        BEGIN
            SELECT RAISE(ABORT, 'forced cleanup failure');
        END
        """
    )
    connection.commit()
    connection.close()

    response = TestClient(app, raise_server_exceptions=False).delete("/api/resumes/3")

    assert response.status_code == 500
    connection = connect_database(database_path)
    assert connection.execute("SELECT 1 FROM resumes WHERE id = 3").fetchone() is not None
    assert connection.execute("SELECT 1 FROM resume_job_matches WHERE resume_id = 3").fetchone() is not None
    assert connection.execute("SELECT 1 FROM job_apply_assists WHERE resume_id = 3").fetchone() is not None
    connection.close()


def test_delete_resume_rejects_active_resume(tmp_path, monkeypatch):
    prepare_database(tmp_path, monkeypatch)

    response = TestClient(app).delete("/api/resumes/1")

    assert response.status_code == 409
    assert response.json()["detail"] == "当前启用简历不能删除，请先启用其他简历"


def test_delete_resume_rejects_base_resume_with_children(tmp_path, monkeypatch):
    prepare_database(tmp_path, monkeypatch)

    response = TestClient(app).delete("/api/resumes/5")

    assert response.status_code == 409
    assert response.json()["detail"] == "该基础简历仍有岗位定制版本，不能删除"


def test_delete_resume_returns_404_when_missing(tmp_path, monkeypatch):
    prepare_database(tmp_path, monkeypatch)

    response = TestClient(app).delete("/api/resumes/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "简历不存在: 999"
