import json
import sqlite3

import pytest

from api.services import cookie_service


VALID_COOKIES = [
    {"name": "__zp_stoken__", "value": "token", "domain": ".zhipin.com", "path": "/"},
    {"name": "zp_at", "value": "access", "domain": ".zhipin.com", "path": "/"},
    {"name": "wt2", "value": "worker", "domain": ".zhipin.com", "path": "/"},
    {"name": "bst", "value": "session", "domain": ".zhipin.com", "path": "/"},
]


def test_parse_cookie_input_accepts_json_and_header():
    parsed_json, json_format = cookie_service.parse_cookie_input(json.dumps(VALID_COOKIES))
    parsed_header, header_format = cookie_service.parse_cookie_input(
        "__zp_stoken__=token; zp_at=access; wt2=worker; bst=session"
    )

    assert json_format == "json"
    assert header_format == "header"
    assert {item["name"] for item in parsed_json} == {item["name"] for item in parsed_header}
    assert all(item["domain"] == ".zhipin.com" for item in parsed_header)


@pytest.mark.parametrize(
    ("body_text", "expected"),
    [("个人中心 退出登录", "valid"), ("请输入验证码完成安全验证", "indeterminate"), ("登录/注册", "invalid")],
)
def test_real_browser_validation_classifies_state_and_always_closes(monkeypatch, body_text, expected):
    page = FakeValidationPage(body_text)
    monkeypatch.setattr("boss.browser.create_browser_page", lambda: page)

    status, _message = cookie_service.validate_cookie_login(VALID_COOKIES)

    assert status == expected
    assert page.quit_called is True
    assert len(page.injected) == len(VALID_COOKIES)


def test_real_browser_validation_accepts_logged_in_user_navigation(monkeypatch):
    page = FakeValidationPage("职位列表", authenticated_dom=True)
    monkeypatch.setattr("boss.browser.create_browser_page", lambda: page)

    status, message = cookie_service.validate_cookie_login(VALID_COOKIES)

    assert status == "valid"
    assert "有效" in message


def test_successful_submission_keeps_history_and_only_latest_is_active(tmp_path, monkeypatch):
    db_path = tmp_path / "career.db"
    cookie_path = tmp_path / "boss_cookies.json"
    cookie_service.ensure_cookie_schema(db_path)
    monkeypatch.setattr(cookie_service, "validate_cookie_login", lambda cookies: ("valid", "登录有效"))

    first = cookie_service.submit_cookie(json.dumps(VALID_COOKIES), db_path=db_path, cookie_path=cookie_path)
    newer = [{**item, "value": f"new-{item['value']}"} for item in VALID_COOKIES]
    second = cookie_service.submit_cookie(json.dumps(newer), db_path=db_path, cookie_path=cookie_path)

    history = cookie_service.list_cookie_history(db_path=db_path)
    assert first["id"] != second["id"]
    assert [item["is_active"] for item in history] == [True, False]
    assert all("cookie_json" not in item for item in history)
    assert json.loads(cookie_path.read_text(encoding="utf-8"))[0]["value"].startswith("new-")


def test_failed_submission_records_only_fingerprint_and_preserves_active_cookie(tmp_path, monkeypatch):
    db_path = tmp_path / "career.db"
    cookie_path = tmp_path / "boss_cookies.json"
    cookie_service.ensure_cookie_schema(db_path)
    monkeypatch.setattr(cookie_service, "validate_cookie_login", lambda cookies: ("valid", "登录有效"))
    active = cookie_service.submit_cookie(json.dumps(VALID_COOKIES), db_path=db_path, cookie_path=cookie_path)
    monkeypatch.setattr(cookie_service, "validate_cookie_login", lambda cookies: ("invalid", "需要登录"))

    failed = cookie_service.submit_cookie(
        "__zp_stoken__=bad; zp_at=bad; wt2=bad; bst=bad",
        db_path=db_path,
        cookie_path=cookie_path,
    )

    with sqlite3.connect(db_path) as conn:
        failed_cookie_json = conn.execute(
            "SELECT cookie_json FROM boss_cookie_records WHERE id = ?", (failed["id"],)
        ).fetchone()[0]
        active_id = conn.execute(
            "SELECT id FROM boss_cookie_records WHERE is_active = 1"
        ).fetchone()[0]
    assert failed["validation_status"] == "invalid"
    assert failed_cookie_json is None
    assert active_id == active["id"]
    status = cookie_service.get_cookie_status(db_path=db_path, cookie_path=cookie_path)
    assert status["validation_status"] == "valid"
    assert status["login_confirmed_at"] is not None


def test_database_failure_falls_back_to_cookie_file(tmp_path, monkeypatch):
    cookie_path = tmp_path / "boss_cookies.json"
    missing_parent_db = tmp_path / "missing" / "career.db"
    monkeypatch.setattr(cookie_service, "validate_cookie_login", lambda cookies: ("valid", "登录有效"))

    result = cookie_service.submit_cookie(
        json.dumps(VALID_COOKIES), db_path=missing_parent_db, cookie_path=cookie_path
    )

    assert result["storage_source"] == "file"
    assert cookie_path.exists()
    assert cookie_service.load_active_cookies(
        db_path=missing_parent_db, cookie_path=cookie_path
    )[1] == "file"
    assert cookie_path.with_suffix(".json.fallback.json").exists()
    history = cookie_service.list_cookie_history(db_path=missing_parent_db, cookie_path=cookie_path)
    assert history[0]["storage_source"] == "file"
    assert "cookie_json" not in history[0]


def test_database_recovery_backfills_fallback_history(tmp_path, monkeypatch):
    db_path = tmp_path / "missing" / "career.db"
    cookie_path = tmp_path / "boss_cookies.json"
    monkeypatch.setattr(cookie_service, "validate_cookie_login", lambda cookies: ("valid", "登录有效"))
    cookie_service.submit_cookie(json.dumps(VALID_COOKIES), db_path=db_path, cookie_path=cookie_path)

    db_path.parent.mkdir()
    cookie_service.ensure_cookie_schema(db_path)
    newer = [{**item, "value": f"new-{item['value']}"} for item in VALID_COOKIES]
    cookie_service.submit_cookie(json.dumps(newer), db_path=db_path, cookie_path=cookie_path)

    history = cookie_service.list_cookie_history(db_path=db_path)
    assert len(history) == 2
    assert {item["storage_source"] for item in history} == {"database", "file"}
    assert sum(item["is_active"] for item in history) == 1
    assert not cookie_path.with_suffix(".json.fallback.json").exists()


def test_malformed_submission_is_recorded_without_raw_cookie(tmp_path):
    db_path = tmp_path / "career.db"
    cookie_path = tmp_path / "boss_cookies.json"
    cookie_service.ensure_cookie_schema(db_path)

    with pytest.raises(ValueError, match="缺少关键字段"):
        cookie_service.submit_cookie("foo=secret", db_path=db_path, cookie_path=cookie_path)

    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT cookie_json, validation_status, cookie_fingerprint FROM boss_cookie_records"
        ).fetchone()
    assert row[0] is None
    assert row[1] == "invalid"
    assert len(row[2]) == 64


class FakeValidationWait:
    def ele_displayed(self, selector, timeout=0):
        return True


class FakeValidationPage:
    def __init__(self, body_text, authenticated_dom=False):
        self.body_text = body_text
        self.authenticated_dom = authenticated_dom
        self.injected = []
        self.quit_called = False
        self.wait = FakeValidationWait()
        self.set = self

    def get(self, url):
        self.url = url

    def cookies(self, cookie):
        self.injected.append(cookie)

    def refresh(self):
        pass

    def ele(self, selector, timeout=0):
        if selector == "css:.nav-figure":
            return object() if self.authenticated_dom else None
        return type("Body", (), {"text": self.body_text})()

    def quit(self):
        self.quit_called = True
