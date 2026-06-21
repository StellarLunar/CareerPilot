import sqlite3

from fastapi.testclient import TestClient

from api.main import app
from api.routes import jobs as jobs_route


def test_greeting_route_is_registered():
    paths = app.openapi().get("paths", {})
    route_schema = paths.get("/api/jobs/{job_id}/greeting")

    assert route_schema is not None
    assert "post" in route_schema


def test_boss_assist_apply_route_is_registered():
    paths = app.openapi().get("paths", {})
    route_schema = paths.get("/api/jobs/{job_id}/boss-assist-apply")

    assert route_schema is not None
    assert "post" in route_schema


def test_greeting_route_generates_and_records_assist(monkeypatch):
    connection = make_apply_assist_route_connection()

    monkeypatch.setattr(
        jobs_route,
        "get_db_connection",
        lambda: connection,
    )

    def fake_generate_greeting(job, resume):
        assert job["id"] == 31
        assert resume["id"] == 7
        return {
            "greeting_text": "您好，我关注到贵司岗位需要 FastAPI 和数据处理经验，我的项目经历比较匹配，期待沟通。",
            "model": "test-model",
        }

    monkeypatch.setattr(
        jobs_route,
        "generate_greeting",
        fake_generate_greeting,
    )

    client = TestClient(app)

    response = client.post("/api/jobs/31/greeting")

    assert response.status_code == 200
    assert response.json()["job_id"] == 31
    assert response.json()["resume_id"] == 7
    assert response.json()["assist_status"] == "generated"
    assert response.json()["model"] == "test-model"
    assert "FastAPI" in response.json()["greeting_text"]

    row = connection.execute(
        "SELECT * FROM job_apply_assists WHERE job_id = ?",
        (31,),
    ).fetchone()

    assert row is not None
    assert row["resume_id"] == 7
    assert row["assist_status"] == "generated"


def test_boss_assist_apply_fills_greeting_and_updates_status(monkeypatch):
    connection = make_apply_assist_route_connection()
    connection.execute(
        """
        INSERT INTO job_apply_assists (
            id,
            job_id,
            resume_id,
            greeting_text,
            assist_status,
            model
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            99,
            31,
            7,
            "您好，我对这个岗位感兴趣。",
            "generated",
            "test-model",
        ),
    )

    monkeypatch.setattr(
        jobs_route,
        "get_db_connection",
        lambda: connection,
    )
    monkeypatch.setattr(
        jobs_route,
        "try_fill_boss_greeting",
        lambda job_url, greeting_text: {
            "status": "filled",
            "message": "已尝试填入打招呼语，请在 BOSS 页面人工确认后发送。",
        },
    )

    client = TestClient(app)

    response = client.post(
        "/api/jobs/31/boss-assist-apply",
        json={"assist_id": 99},
    )

    assert response.status_code == 200
    assert response.json()["assist_id"] == 99
    assert response.json()["job_id"] == 31
    assert response.json()["assist_status"] == "filled"

    row = connection.execute(
        "SELECT assist_status, error_message FROM job_apply_assists WHERE id = ?",
        (99,),
    ).fetchone()

    assert row["assist_status"] == "filled"
    assert row["error_message"] is None


def test_boss_assist_apply_marks_blocked_when_boss_page_is_blocked(monkeypatch):
    connection = make_apply_assist_route_connection()
    connection.execute(
        """
        INSERT INTO job_apply_assists (
            id,
            job_id,
            resume_id,
            greeting_text,
            assist_status,
            model
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            99,
            31,
            7,
            "您好，我对这个岗位感兴趣。",
            "generated",
            "test-model",
        ),
    )

    monkeypatch.setattr(
        jobs_route,
        "get_db_connection",
        lambda: connection,
    )

    def fake_try_fill_boss_greeting(job_url, greeting_text):
        raise jobs_route.ApplyAssistBlockedError("BOSS 页面被阻断: 登录")

    monkeypatch.setattr(
        jobs_route,
        "try_fill_boss_greeting",
        fake_try_fill_boss_greeting,
    )

    client = TestClient(app)

    response = client.post(
        "/api/jobs/31/boss-assist-apply",
        json={"assist_id": 99},
    )

    assert response.status_code == 200
    assert response.json()["assist_status"] == "blocked"
    assert "登录" in response.json()["message"]

    row = connection.execute(
        "SELECT assist_status, error_message FROM job_apply_assists WHERE id = ?",
        (99,),
    ).fetchone()

    assert row["assist_status"] == "blocked"
    assert "登录" in row["error_message"]


def make_apply_assist_route_connection():
    connection = sqlite3.connect(
        ":memory:",
        check_same_thread=False,
    )

    connection.row_factory = sqlite3.Row

    connection.executescript(
        """
        CREATE TABLE jobs (
            id INTEGER PRIMARY KEY,
            title TEXT,
            company TEXT,
            description TEXT,
            job_url TEXT
        );

        CREATE TABLE resumes (
            id INTEGER PRIMARY KEY,
            content TEXT,
            resume_type TEXT,
            target_job_id INTEGER,
            status TEXT
        );

        CREATE TABLE job_apply_assists (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER NOT NULL,
            resume_id INTEGER,
            greeting_text TEXT NOT NULL,
            assist_status TEXT NOT NULL DEFAULT 'generated',
            error_message TEXT,
            model TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        INSERT INTO jobs (
            id,
            title,
            company,
            description,
            job_url
        )
        VALUES (
            31,
            'Python 后端工程师',
            '示例科技',
            '负责 FastAPI 接口和数据处理',
            'https://www.zhipin.com/job_detail/test.html'
        );

        INSERT INTO resumes (
            id,
            content,
            resume_type,
            target_job_id,
            status
        )
        VALUES (
            7,
            '熟悉 Python、FastAPI 和数据处理',
            'job_custom',
            31,
            'active'
        );
        """
    )

    return NonClosingConnection(connection)


class NonClosingConnection:
    def __init__(self, connection):
        self.connection = connection

    def cursor(self):
        return self.connection.cursor()

    def execute(self, *args, **kwargs):
        return self.connection.execute(*args, **kwargs)

    def executescript(self, *args, **kwargs):
        return self.connection.executescript(*args, **kwargs)

    def commit(self):
        return self.connection.commit()

    def close(self):
        return None
