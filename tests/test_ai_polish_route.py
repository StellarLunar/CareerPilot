from api.main import app  # 导入 FastAPI 应用
import sqlite3  # 导入 SQLite，用于创建内存测试数据库

from fastapi.testclient import TestClient  # 导入 FastAPI 测试客户端

from api.routes import ai as ai_route  # 导入 AI 路由模块，便于替换依赖

import pytest  # 导入 pytest，用于断言不应调用 AI 服务


def test_ai_polish_route_is_registered():  # 测试润色接口已经注册
    paths = app.openapi().get("paths", {})  # 读取 FastAPI 的 OpenAPI 路径表

    route_schema = paths.get(  # 查找目标润色接口
        "/api/resumes/{resume_id}/ai-polish-section"
    )

    assert route_schema is not None  # 验证接口路径存在

    assert "post" in route_schema  # 验证接口使用 POST 方法

def test_ai_polish_route_returns_preview(monkeypatch):  # 测试润色接口成功流程
    connection = sqlite3.connect(  # 创建内存数据库
        ":memory:",
        check_same_thread=False,
    )

    connection.row_factory = sqlite3.Row  # 让查询结果支持字段名称

    connection.executescript(  # 创建测试需要的最小表和数据
        """
        CREATE TABLE resumes (
            id INTEGER PRIMARY KEY,
            content TEXT,
            resume_type TEXT,
            target_job_id INTEGER
        );

        CREATE TABLE jobs (
            id INTEGER PRIMARY KEY,
            title TEXT,
            company TEXT,
            description TEXT
        );

        INSERT INTO resumes (
            id,
            content,
            resume_type,
            target_job_id
        )
        VALUES (
            5,
            '熟悉 Python 和 FastAPI',
            'job_custom',
            9
        );

        INSERT INTO jobs (
            id,
            title,
            company,
            description
        )
        VALUES (
            9,
            'Python 后端工程师',
            '示例科技',
            '要求熟悉 FastAPI'
        );
        """
    )

    monkeypatch.setattr(  # 让路由使用内存数据库
        ai_route,
        "get_db_connection",
        lambda: connection,
    )

    expected_result = {  # 定义假的 AI 润色结果
        "original_text": "负责后端接口开发",
        "polished_text": "负责基于 FastAPI 开发后端接口",
        "reason": "表达更具体",
        "matched_keywords": ["FastAPI"],
        "model": "test-model",
    }

    def fake_polish_resume_section(  # 定义假的 AI 服务函数
        selected_text,
        resume_content,
        job,
        action,
    ):
        assert selected_text == "负责后端接口开发"
        assert resume_content == "熟悉 Python 和 FastAPI"
        assert job["id"] == 9
        assert action == "polish"

        return expected_result

    monkeypatch.setattr(  # 替换真实 AI 服务，禁止网络请求
        ai_route,
        "polish_resume_section",
        fake_polish_resume_section,
        raising=False,
    )

    client = TestClient(app)  # 创建接口测试客户端

    response = client.post(  # 请求润色接口
        "/api/resumes/5/ai-polish-section",
        json={
            "selected_text": "负责后端接口开发",
            "action": "polish",
        },
    )

    assert response.status_code == 200  # 验证接口成功

    assert response.json() == expected_result  # 验证返回润色预览    


def test_ai_polish_route_returns_404_when_resume_missing(monkeypatch):  # 测试简历不存在
    connection = sqlite3.connect(  # 创建空的内存数据库
        ":memory:",
        check_same_thread=False,
    )

    connection.row_factory = sqlite3.Row  # 启用按字段读取查询结果

    connection.execute(  # 创建最小简历表，但不插入数据
        """
        CREATE TABLE resumes (
            id INTEGER PRIMARY KEY,
            content TEXT,
            resume_type TEXT,
            target_job_id INTEGER
        )
        """
    )

    monkeypatch.setattr(  # 让路由使用空的测试数据库
        ai_route,
        "get_db_connection",
        lambda: connection,
    )

    client = TestClient(  # 创建测试客户端并保留服务器错误响应
        app,
        raise_server_exceptions=False,
    )

    response = client.post(  # 请求不存在的简历
        "/api/resumes/999/ai-polish-section",
        json={
            "selected_text": "负责后端接口开发",
            "action": "polish",
        },
    )

    assert response.status_code == 404  # 验证返回简历不存在

    assert response.json()["detail"] == "简历不存在: 999"  # 验证错误信息


def test_ai_polish_route_rejects_non_job_custom_resume(monkeypatch):  # 测试非岗位定制简历不能润色
    connection = sqlite3.connect(
        ":memory:",
        check_same_thread=False,
    )

    connection.row_factory = sqlite3.Row

    connection.executescript(
        """
        CREATE TABLE resumes (
            id INTEGER PRIMARY KEY,
            content TEXT,
            resume_type TEXT,
            target_job_id INTEGER
        );

        CREATE TABLE jobs (
            id INTEGER PRIMARY KEY,
            title TEXT,
            company TEXT,
            description TEXT
        );

        INSERT INTO resumes (
            id,
            content,
            resume_type,
            target_job_id
        )
        VALUES (
            5,
            '通用简历内容',
            'base',
            NULL
        );
        """
    )

    monkeypatch.setattr(
        ai_route,
        "get_db_connection",
        lambda: connection,
    )

    monkeypatch.setattr(
        ai_route,
        "polish_resume_section",
        lambda *args, **kwargs: pytest.fail("非岗位定制简历不应调用 AI 服务"),
        raising=False,
    )

    client = TestClient(
        app,
        raise_server_exceptions=False,
    )

    response = client.post(
        "/api/resumes/5/ai-polish-section",
        json={
            "selected_text": "负责后端接口开发",
            "action": "polish",
        },
    )

    assert response.status_code == 400

    assert response.json()["detail"] == "只有岗位定制简历可以使用该接口"


def make_polish_route_connection(include_job=True):  # 创建润色接口测试数据库
    connection = sqlite3.connect(
        ":memory:",
        check_same_thread=False,
    )

    connection.row_factory = sqlite3.Row

    connection.executescript(
        """
        CREATE TABLE resumes (
            id INTEGER PRIMARY KEY,
            content TEXT,
            resume_type TEXT,
            target_job_id INTEGER
        );

        CREATE TABLE jobs (
            id INTEGER PRIMARY KEY,
            title TEXT,
            company TEXT,
            description TEXT
        );

        INSERT INTO resumes (
            id,
            content,
            resume_type,
            target_job_id
        )
        VALUES (
            5,
            '熟悉 Python 和 FastAPI',
            'job_custom',
            9
        );
        """
    )

    if include_job:
        connection.execute(
            """
            INSERT INTO jobs (
                id,
                title,
                company,
                description
            )
            VALUES (
                9,
                'Python 后端工程师',
                '示例科技',
                '要求熟悉 FastAPI'
            )
            """
        )

    return connection


def test_ai_polish_route_returns_404_when_target_job_missing(monkeypatch):  # 测试目标岗位不存在
    connection = make_polish_route_connection(include_job=False)

    monkeypatch.setattr(
        ai_route,
        "get_db_connection",
        lambda: connection,
    )

    monkeypatch.setattr(
        ai_route,
        "polish_resume_section",
        lambda *args, **kwargs: pytest.fail("岗位不存在时不应调用 AI 服务"),
        raising=False,
    )

    client = TestClient(
        app,
        raise_server_exceptions=False,
    )

    response = client.post(
        "/api/resumes/5/ai-polish-section",
        json={
            "selected_text": "负责后端接口开发",
            "action": "polish",
        },
    )

    assert response.status_code == 404

    assert response.json()["detail"] == "岗位不存在: 9"


def test_ai_polish_route_rejects_blank_selected_text(monkeypatch):  # 测试选中文本不能为空
    monkeypatch.setattr(
        ai_route,
        "get_db_connection",
        lambda: pytest.fail("空选中文本不应访问数据库"),
    )

    client = TestClient(
        app,
        raise_server_exceptions=False,
    )

    response = client.post(
        "/api/resumes/5/ai-polish-section",
        json={
            "selected_text": "   ",
            "action": "polish",
        },
    )

    assert response.status_code == 400

    assert response.json()["detail"] == "选中内容不能为空"


def test_ai_polish_route_maps_ai_configuration_error(monkeypatch):  # 测试 AI 配置异常映射
    connection = make_polish_route_connection()

    monkeypatch.setattr(
        ai_route,
        "get_db_connection",
        lambda: connection,
    )

    def fake_polish_resume_section(*args, **kwargs):
        raise ai_route.AIServiceConfigurationError("AI_MODEL 未配置")

    monkeypatch.setattr(
        ai_route,
        "polish_resume_section",
        fake_polish_resume_section,
        raising=False,
    )

    client = TestClient(
        app,
        raise_server_exceptions=False,
    )

    response = client.post(
        "/api/resumes/5/ai-polish-section",
        json={
            "selected_text": "负责后端接口开发",
            "action": "polish",
        },
    )

    assert response.status_code == 400

    assert response.json()["detail"] == "AI_MODEL 未配置"


def test_ai_polish_route_maps_ai_call_error(monkeypatch):  # 测试 AI 调用异常映射
    connection = make_polish_route_connection()

    monkeypatch.setattr(
        ai_route,
        "get_db_connection",
        lambda: connection,
    )

    def fake_polish_resume_section(*args, **kwargs):
        raise ai_route.AIServiceCallError("AI 调用失败: timeout")

    monkeypatch.setattr(
        ai_route,
        "polish_resume_section",
        fake_polish_resume_section,
        raising=False,
    )

    client = TestClient(
        app,
        raise_server_exceptions=False,
    )

    response = client.post(
        "/api/resumes/5/ai-polish-section",
        json={
            "selected_text": "负责后端接口开发",
            "action": "polish",
        },
    )

    assert response.status_code == 502

    assert response.json()["detail"] == "AI 调用失败: timeout"


def test_ai_polish_route_maps_ai_response_error(monkeypatch):  # 测试 AI 响应异常映射
    connection = make_polish_route_connection()

    monkeypatch.setattr(
        ai_route,
        "get_db_connection",
        lambda: connection,
    )

    def fake_polish_resume_section(*args, **kwargs):
        raise ai_route.AIServiceResponseError("AI 返回内容无法解析")

    monkeypatch.setattr(
        ai_route,
        "polish_resume_section",
        fake_polish_resume_section,
        raising=False,
    )

    client = TestClient(
        app,
        raise_server_exceptions=False,
    )

    response = client.post(
        "/api/resumes/5/ai-polish-section",
        json={
            "selected_text": "负责后端接口开发",
            "action": "polish",
        },
    )

    assert response.status_code == 502

    assert response.json()["detail"] == "AI 返回内容无法解析"    