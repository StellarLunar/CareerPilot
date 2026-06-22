import hashlib
import json
import os
import sqlite3
from datetime import datetime
from http.cookies import SimpleCookie
from pathlib import Path

from boss.cookies import REQUIRED_COOKIE_NAMES, load_boss_cookies


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_COOKIE_PATH = PROJECT_ROOT / "data" / "cookies" / "boss_cookies.json"
MAX_COOKIE_INPUT_BYTES = 64 * 1024
COOKIE_FIELDS = {
    "name", "value", "domain", "path", "expirationDate", "hostOnly", "httpOnly",
    "sameSite", "secure", "session", "storeId",
}
AUTHENTICATED_MARKERS = ("退出登录", "个人中心")
AUTHENTICATED_SELECTORS = ("css:.nav-figure",)
INVALID_MARKERS = ("登录/注册", "请先登录", "输入手机号")
INDETERMINATE_MARKERS = ("验证码", "安全验证", "账号异常")


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def ensure_cookie_schema(db_path: str | Path) -> None:
    with sqlite3.connect(str(db_path)) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS boss_cookie_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cookie_json TEXT,
                cookie_fingerprint TEXT NOT NULL,
                cookie_count INTEGER NOT NULL DEFAULT 0,
                input_format TEXT NOT NULL,
                validation_status TEXT NOT NULL,
                validation_message TEXT,
                submitted_at TEXT NOT NULL,
                login_confirmed_at TEXT,
                last_validated_at TEXT NOT NULL,
                validation_count INTEGER NOT NULL DEFAULT 1,
                is_active INTEGER NOT NULL DEFAULT 0,
                storage_source TEXT NOT NULL DEFAULT 'database'
            )
            """
        )
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_boss_cookie_active "
            "ON boss_cookie_records(is_active) WHERE is_active = 1"
        )


def parse_cookie_input(content: str) -> tuple[list[dict], str]:
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Cookie 内容不能为空")
    if len(content.encode("utf-8")) > MAX_COOKIE_INPUT_BYTES:
        raise ValueError("Cookie 内容不能超过 64 KB")
    stripped = content.strip()
    if stripped.startswith("["):
        raw = json.loads(stripped)
        if not isinstance(raw, list):
            raise ValueError("Cookie JSON 顶层必须是数组")
        cookies = []
        for item in raw:
            if not isinstance(item, dict) or not item.get("name"):
                continue
            normalized = {key: value for key, value in item.items() if key in COOKIE_FIELDS}
            normalized["name"] = str(normalized["name"])
            normalized["value"] = str(normalized.get("value", ""))
            normalized.setdefault("domain", ".zhipin.com")
            normalized.setdefault("path", "/")
            cookies.append(normalized)
        input_format = "json"
    else:
        parsed = SimpleCookie()
        parsed.load(stripped)
        cookies = [
            {"name": name, "value": morsel.value, "domain": ".zhipin.com", "path": "/", "secure": True}
            for name, morsel in parsed.items()
        ]
        input_format = "header"
    missing = REQUIRED_COOKIE_NAMES - {cookie["name"] for cookie in cookies}
    if missing:
        raise ValueError(f"Cookie 缺少关键字段: {', '.join(sorted(missing))}")
    return cookies, input_format


def cookie_fingerprint(cookies: list[dict] | str) -> str:
    payload = cookies.strip() if isinstance(cookies, str) else json.dumps(
        cookies, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def apply_cookie_list(page, cookies: list[dict]) -> None:
    page.get("https://www.zhipin.com/")
    for cookie in cookies:
        page.set.cookies(cookie)
    page.refresh()


def validate_cookie_login(cookies: list[dict]) -> tuple[str, str]:
    from boss.browser import create_browser_page

    page = None
    try:
        page = create_browser_page()
        apply_cookie_list(page, cookies)
        page.get("https://www.zhipin.com/web/geek/job")
        if hasattr(page, "wait"):
            page.wait.ele_displayed("xpath://body", timeout=20)
        body = page.ele("xpath://body", timeout=5)
        body_text = body.text if body else ""
        if any(marker in body_text for marker in AUTHENTICATED_MARKERS):
            return "valid", "已确认 BOSS 登录状态有效"
        if any(marker in body_text for marker in INDETERMINATE_MARKERS):
            return "indeterminate", "BOSS 要求安全验证，暂时无法确认登录状态"
        if any(marker in body_text for marker in INVALID_MARKERS):
            return "invalid", "BOSS 登录状态已失效"
        if any(page.ele(selector, timeout=2) for selector in AUTHENTICATED_SELECTORS):
            return "valid", "已确认 BOSS 登录状态有效"
        return "indeterminate", "页面缺少明确登录信号，暂时无法确认"
    except Exception as exc:
        return "indeterminate", f"登录验证失败: {exc}"
    finally:
        if page is not None:
            page.quit()


def _atomic_write_cookie_file(cookie_path: Path, cookies: list[dict]) -> None:
    cookie_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = cookie_path.with_suffix(cookie_path.suffix + ".tmp")
    temp_path.write_text(json.dumps(cookies, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp_path, cookie_path)


def _fallback_metadata_path(cookie_path: Path) -> Path:
    return cookie_path.with_suffix(cookie_path.suffix + ".fallback.json")


def _append_fallback_metadata(cookie_path: Path, record: dict) -> None:
    metadata_path = _fallback_metadata_path(cookie_path)
    records = []
    if metadata_path.exists():
        try:
            loaded = json.loads(metadata_path.read_text(encoding="utf-8"))
            records = loaded if isinstance(loaded, list) else []
        except (OSError, json.JSONDecodeError):
            records = []
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = metadata_path.with_suffix(metadata_path.suffix + ".tmp")
    temp_path.write_text(json.dumps([*records, record], ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp_path, metadata_path)


def _fallback_record(
    *, fingerprint: str, cookie_count: int, input_format: str, status: str, message: str
) -> dict:
    timestamp = now_text()
    return {
        "cookie_fingerprint": fingerprint,
        "cookie_count": cookie_count,
        "input_format": input_format,
        "validation_status": status,
        "validation_message": message,
        "submitted_at": timestamp,
        "login_confirmed_at": timestamp if status == "valid" else None,
        "last_validated_at": timestamp,
        "validation_count": 1,
        "storage_source": "file",
    }


def _reconcile_fallback_history(db_path: Path, cookie_path: Path) -> None:
    metadata_path = _fallback_metadata_path(cookie_path)
    if not metadata_path.exists():
        return
    try:
        records = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return
    if not isinstance(records, list) or not records:
        metadata_path.unlink(missing_ok=True)
        return
    file_cookies = None
    try:
        file_cookies = load_boss_cookies(str(cookie_path))
    except (FileNotFoundError, ValueError, json.JSONDecodeError):
        pass
    file_fingerprint = cookie_fingerprint(file_cookies) if file_cookies else None
    last_matching_valid = next(
        (
            index for index in range(len(records) - 1, -1, -1)
            if records[index].get("validation_status") == "valid"
            and records[index].get("cookie_fingerprint") == file_fingerprint
        ),
        None,
    )
    with sqlite3.connect(str(db_path)) as conn:
        conn.execute("UPDATE boss_cookie_records SET is_active = 0 WHERE is_active = 1")
        for index, record in enumerate(records):
            is_active = index == last_matching_valid
            conn.execute(
                """
                INSERT INTO boss_cookie_records (
                    cookie_json, cookie_fingerprint, cookie_count, input_format,
                    validation_status, validation_message, submitted_at,
                    login_confirmed_at, last_validated_at, validation_count,
                    is_active, storage_source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'file')
                """,
                (
                    json.dumps(file_cookies, ensure_ascii=False) if is_active else None,
                    record["cookie_fingerprint"], record.get("cookie_count", 0),
                    record.get("input_format", "unknown"), record["validation_status"],
                    record.get("validation_message"), record["submitted_at"],
                    record.get("login_confirmed_at"), record["last_validated_at"],
                    record.get("validation_count", 1), 1 if is_active else 0,
                ),
            )
    metadata_path.unlink(missing_ok=True)


def _public_record(row: sqlite3.Row | dict) -> dict:
    record = dict(row)
    record.pop("cookie_json", None)
    record["is_active"] = bool(record.get("is_active"))
    return record


def _insert_record(db_path: Path, cookies: list[dict], input_format: str, status: str, message: str) -> dict:
    timestamp = now_text()
    is_valid = status == "valid"
    with sqlite3.connect(str(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        if is_valid:
            conn.execute("UPDATE boss_cookie_records SET is_active = 0 WHERE is_active = 1")
        cursor = conn.execute(
            """
            INSERT INTO boss_cookie_records (
                cookie_json, cookie_fingerprint, cookie_count, input_format,
                validation_status, validation_message, submitted_at,
                login_confirmed_at, last_validated_at, validation_count,
                is_active, storage_source
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, 'database')
            """,
            (
                json.dumps(cookies, ensure_ascii=False) if is_valid else None,
                cookie_fingerprint(cookies), len(cookies), input_format, status, message,
                timestamp, timestamp if is_valid else None, timestamp, 1 if is_valid else 0,
            ),
        )
        row = conn.execute("SELECT * FROM boss_cookie_records WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return _public_record(row)


def _insert_invalid_input(db_path: Path, content: str, message: str) -> None:
    timestamp = now_text()
    with sqlite3.connect(str(db_path)) as conn:
        conn.execute(
            """
            INSERT INTO boss_cookie_records (
                cookie_json, cookie_fingerprint, cookie_count, input_format,
                validation_status, validation_message, submitted_at,
                login_confirmed_at, last_validated_at, validation_count,
                is_active, storage_source
            ) VALUES (NULL, ?, 0, ?, 'invalid', ?, ?, NULL, ?, 1, 0, 'database')
            """,
            (
                cookie_fingerprint(content),
                "json" if content.lstrip().startswith("[") else "header",
                message,
                timestamp,
                timestamp,
            ),
        )


def submit_cookie(content: str, *, db_path: str | Path | None = None, cookie_path: str | Path | None = None) -> dict:
    from api import db as api_db

    target_db = Path(db_path) if db_path is not None else api_db.DB_PATH
    target_cookie = Path(cookie_path) if cookie_path is not None else DEFAULT_COOKIE_PATH
    try:
        cookies, input_format = parse_cookie_input(content)
    except ValueError as exc:
        record = _fallback_record(
            fingerprint=cookie_fingerprint(content), cookie_count=0,
            input_format="json" if content.lstrip().startswith("[") else "header",
            status="invalid", message=str(exc),
        )
        try:
            _reconcile_fallback_history(target_db, target_cookie)
            _insert_invalid_input(target_db, content, str(exc))
        except (sqlite3.Error, OSError, json.JSONDecodeError):
            _append_fallback_metadata(target_cookie, record)
        raise
    status, message = validate_cookie_login(cookies)
    try:
        _reconcile_fallback_history(target_db, target_cookie)
        record = _insert_record(target_db, cookies, input_format, status, message)
    except sqlite3.Error:
        fallback = _fallback_record(
            fingerprint=cookie_fingerprint(cookies), cookie_count=len(cookies),
            input_format=input_format, status=status, message=message,
        )
        _append_fallback_metadata(target_cookie, fallback)
        if status != "valid":
            return {"id": None, "validation_status": status, "validation_message": message,
                    "storage_source": "file", "is_active": False}
        _atomic_write_cookie_file(target_cookie, cookies)
        return {"id": None, "validation_status": status, "validation_message": message,
                "storage_source": "file", "is_active": True, "cookie_count": len(cookies)}
    if status == "valid":
        try:
            _atomic_write_cookie_file(target_cookie, cookies)
        except OSError as exc:
            record["backup_warning"] = str(exc)
    return record


def list_cookie_history(
    *, db_path: str | Path | None = None, cookie_path: str | Path | None = None, limit: int = 20
) -> list[dict]:
    from api import db as api_db

    target_db = Path(db_path) if db_path is not None else api_db.DB_PATH
    target_cookie = Path(cookie_path) if cookie_path is not None else DEFAULT_COOKIE_PATH
    try:
        with sqlite3.connect(str(target_db)) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM boss_cookie_records ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
            return [_public_record(row) for row in rows]
    except sqlite3.Error:
        metadata_path = _fallback_metadata_path(target_cookie)
        try:
            records = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []
        items = []
        for record in reversed(records[-limit:]):
            item = dict(record)
            item["id"] = None
            item["is_active"] = False
            items.append(item)
        for item in items:
            if item.get("validation_status") == "valid":
                item["is_active"] = True
                break
        return items


def load_active_cookies(*, db_path: str | Path | None = None, cookie_path: str | Path | None = None) -> tuple[list[dict], str]:
    from api import db as api_db

    target_db = Path(db_path) if db_path is not None else api_db.DB_PATH
    target_cookie = Path(cookie_path) if cookie_path is not None else DEFAULT_COOKIE_PATH
    try:
        with sqlite3.connect(str(target_db)) as conn:
            row = conn.execute(
                "SELECT cookie_json FROM boss_cookie_records WHERE is_active = 1 ORDER BY id DESC LIMIT 1"
            ).fetchone()
            if row and row[0]:
                return json.loads(row[0]), "database"
    except (sqlite3.Error, json.JSONDecodeError):
        pass
    return load_boss_cookies(str(target_cookie)), "file"


def get_cookie_status(*, db_path: str | Path | None = None, cookie_path: str | Path | None = None) -> dict:
    from api import db as api_db

    try:
        cookies, source = load_active_cookies(db_path=db_path, cookie_path=cookie_path)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        return {"configured": False, "ready": False, "message": str(exc), "storage_source": None}
    active = None
    try:
        target_db = Path(db_path) if db_path is not None else api_db.DB_PATH
        with sqlite3.connect(str(target_db)) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM boss_cookie_records WHERE is_active = 1 ORDER BY id DESC LIMIT 1"
            ).fetchone()
            active = _public_record(row) if row else None
    except sqlite3.Error:
        pass
    return {
        "configured": True, "ready": bool(active is None or active.get("validation_status") == "valid"),
        "storage_source": source, "cookie_count": len(cookies),
        "validation_status": active.get("validation_status") if active else "valid",
        "login_confirmed_at": active.get("login_confirmed_at") if active else None,
        "message": active.get("validation_message") if active else "已从配置文件加载 Cookie",
    }


def revalidate_active_cookie(*, db_path: str | Path | None = None, cookie_path: str | Path | None = None) -> dict:
    from api import db as api_db

    target_db = Path(db_path) if db_path is not None else api_db.DB_PATH
    cookies, source = load_active_cookies(db_path=target_db, cookie_path=cookie_path)
    status, message = validate_cookie_login(cookies)
    timestamp = now_text()
    if source == "database":
        with sqlite3.connect(str(target_db)) as conn:
            conn.row_factory = sqlite3.Row
            conn.execute(
                "UPDATE boss_cookie_records SET validation_status = ?, validation_message = ?, "
                "last_validated_at = ?, validation_count = validation_count + 1, "
                "login_confirmed_at = CASE WHEN ? = 'valid' THEN ? ELSE login_confirmed_at END "
                "WHERE is_active = 1",
                (status, message, timestamp, status, timestamp),
            )
            row = conn.execute("SELECT * FROM boss_cookie_records WHERE is_active = 1").fetchone()
            return _public_record(row)
    return {"id": None, "validation_status": status, "validation_message": message,
            "storage_source": "file", "is_active": status == "valid", "last_validated_at": timestamp}
