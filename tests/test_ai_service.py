import importlib  # 导入动态模块加载工具

import pytest  # 导入 pytest 测试工具

from types import SimpleNamespace  # 导入简单对象工具，用来模拟 DeepSeek 响应

def test_build_resume_polish_prompt_contains_required_context():  # 测试提示词包含必要上下文
    try:  # 尝试加载尚未实现的 AI 服务模块
        ai_service = importlib.import_module("api.services.ai_service")  # 动态导入服务模块

    except ModuleNotFoundError as exc:  # 捕获模块尚未创建的情况
        pytest.fail(f"AI 服务模块尚未创建: {exc}")  # 让测试以明确原因失败

    build_prompt = getattr(ai_service, "build_resume_polish_prompt", None)  # 查找提示词函数

    assert build_prompt is not None  # 验证提示词函数存在

    prompt = build_prompt(  # 构造润色提示词
        selected_text="负责后端接口开发",  # 传入选中的原文
        resume_content="熟悉 Python 和 FastAPI",  # 传入完整简历上下文
        job={  # 传入目标岗位信息
            "title": "Python 后端工程师",
            "company": "示例科技",
            "description": "要求熟悉 FastAPI 和 SQLite",
        },
    )

    assert "负责后端接口开发" in prompt  # 验证包含选中文字
    assert "熟悉 Python 和 FastAPI" in prompt  # 验证包含完整简历
    assert "要求熟悉 FastAPI 和 SQLite" in prompt  # 验证包含岗位 JD
    assert "不得虚构" in prompt  # 验证提示词禁止虚构经历
    assert "只返回 JSON" in prompt
    assert "polished_text" in prompt
    assert "reason" in prompt
    assert "matched_keywords" in prompt


def test_parse_resume_polish_response_accepts_json_code_block():  # 测试解析带代码块的 AI 响应
    ai_service = importlib.import_module("api.services.ai_service")  # 导入 AI 服务模块

    parse_response = getattr(ai_service, "parse_resume_polish_response", None)  # 查找响应解析函数

    assert parse_response is not None  # 当前应因解析函数尚未实现而失败

    raw_response = """```json
{
  "polished_text": "负责基于 FastAPI 开发后端接口",
  "reason": "补充技术关键词并使表达更具体",
  "matched_keywords": ["FastAPI", "后端接口"]
}
```"""  # 模拟 DeepSeek 返回的 JSON 代码块

    result = parse_response(raw_response)  # 解析 AI 原始响应

    assert result["polished_text"] == "负责基于 FastAPI 开发后端接口"  # 验证润色结果
    assert result["reason"] == "补充技术关键词并使表达更具体"  # 验证修改理由
    assert result["matched_keywords"] == ["FastAPI", "后端接口"]  # 验证匹配关键词


def test_polish_resume_section_returns_normalized_result(monkeypatch):  # 测试完整润色调用流程
    ai_service = importlib.import_module("api.services.ai_service")  # 导入 AI 服务模块

    polish_section = getattr(ai_service, "polish_resume_section", None)  # 查找润色服务函数

    assert polish_section is not None  # 当前应因润色函数尚未实现而失败

    config_values = iter(  # 准备模拟的 AI 配置
        ["test-api-key", "https://example.com/v1", "test-model"]
    )

    monkeypatch.setattr(  # 替换真实配置读取函数
        ai_service,
        "get_config_value",
        lambda *names: next(config_values),
    )

    request_options = {}  # 保存发送给模型的请求参数

    def fake_create(**kwargs):  # 定义假的聊天补全方法
        request_options.update(kwargs)  # 记录调用参数

        return SimpleNamespace(  # 返回模拟的 DeepSeek 响应
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=(
                            '{"polished_text":"负责基于 FastAPI 开发后端接口",'
                            '"reason":"表达更具体",'
                            '"matched_keywords":["FastAPI"]}'
                        )
                    )
                )
            ]
        )

    fake_client = SimpleNamespace(  # 构造假的 OpenAI-compatible 客户端
        chat=SimpleNamespace(
            completions=SimpleNamespace(create=fake_create)
        )
    )

    monkeypatch.setattr(  # 禁止测试调用真实网络
        ai_service,
        "OpenAI",
        lambda **kwargs: fake_client,
    )

    result = polish_section(  # 调用待实现的润色服务
        selected_text="负责后端接口开发",
        resume_content="熟悉 Python 和 FastAPI",
        job={
            "title": "Python 后端工程师",
            "company": "示例科技",
            "description": "要求熟悉 FastAPI",
        },
        action="polish",
    )

    assert result["original_text"] == "负责后端接口开发"  # 验证返回原文
    assert result["polished_text"] == "负责基于 FastAPI 开发后端接口"  # 验证润色结果
    assert result["reason"] == "表达更具体"  # 验证修改理由
    assert result["matched_keywords"] == ["FastAPI"]  # 验证岗位关键词
    assert result["model"] == "test-model"  # 验证模型名称
    assert request_options["model"] == "test-model"  # 验证调用了正确模型    



def test_polish_resume_section_rejects_missing_api_key(monkeypatch):  # 测试缺少 API Key
    ai_service = importlib.import_module("api.services.ai_service")  # 导入 AI 服务模块

    config_error = getattr(ai_service, "AIServiceConfigurationError", None)  # 查找配置异常类型

    assert config_error is not None  # 当前应因配置异常尚未定义而失败

    config_values = iter(  # 模拟缺少 API Key 的配置
        [None, "https://example.com/v1", "test-model"]
    )

    monkeypatch.setattr(  # 替换真实配置读取函数
        ai_service,
        "get_config_value",
        lambda *names: next(config_values),
    )

    with pytest.raises(config_error, match="AI_API_KEY"):  # 验证抛出明确配置错误
        ai_service.polish_resume_section(
            selected_text="负责后端接口开发",
            resume_content="熟悉 Python 和 FastAPI",
            job={
                "title": "Python 后端工程师",
                "company": "示例科技",
                "description": "要求熟悉 FastAPI",
            },
            action="polish",
        )



@pytest.mark.parametrize(  # 使用同一个测试覆盖两种缺失配置
    ("config_values", "expected_message"),
    [
        (
            ["test-api-key", None, "test-model"],
            "AI_BASE_URL",
        ),
        (
            ["test-api-key", "https://example.com/v1", None],
            "AI_MODEL",
        ),
    ],
)
def test_polish_resume_section_rejects_incomplete_config(  # 测试不完整的 AI 配置
    monkeypatch,
    config_values,
    expected_message,
):
    ai_service = importlib.import_module("api.services.ai_service")  # 导入 AI 服务模块

    values = iter(config_values)  # 创建配置值迭代器

    monkeypatch.setattr(  # 替换真实配置读取函数
        ai_service,
        "get_config_value",
        lambda *names: next(values),
    )

    monkeypatch.setattr(  # 确保配置错误时不会创建 AI 客户端
        ai_service,
        "OpenAI",
        lambda **kwargs: pytest.fail("配置不完整时不应创建 AI 客户端"),
    )

    with pytest.raises(  # 验证服务抛出明确的配置异常
        ai_service.AIServiceConfigurationError,
        match=expected_message,
    ):
        ai_service.polish_resume_section(
            selected_text="负责后端接口开发",
            resume_content="熟悉 Python 和 FastAPI",
            job={
                "title": "Python 后端工程师",
                "company": "示例科技",
                "description": "要求熟悉 FastAPI",
            },
            action="polish",
        )


def test_polish_resume_section_wraps_ai_call_error(monkeypatch):  # 测试 AI 调用异常
    ai_service = importlib.import_module("api.services.ai_service")  # 导入服务模块

    call_error = getattr(ai_service, "AIServiceCallError", None)  # 查找调用异常类型

    assert call_error is not None  # 当前应因异常类型尚未定义而失败

    config_values = iter(  # 准备完整的模拟配置
        ["test-api-key", "https://example.com/v1", "test-model"]
    )

    monkeypatch.setattr(  # 替换真实配置读取
        ai_service,
        "get_config_value",
        lambda *names: next(config_values),
    )

    def raise_call_error(**kwargs):  # 模拟 DeepSeek 调用失败
        raise RuntimeError("connection timeout")

    fake_client = SimpleNamespace(  # 创建假的 AI 客户端
        chat=SimpleNamespace(
            completions=SimpleNamespace(create=raise_call_error)
        )
    )

    monkeypatch.setattr(  # 禁止调用真实网络
        ai_service,
        "OpenAI",
        lambda **kwargs: fake_client,
    )

    with pytest.raises(call_error, match="AI 调用失败"):  # 验证异常被统一转换
        ai_service.polish_resume_section(
            selected_text="负责后端接口开发",
            resume_content="熟悉 Python 和 FastAPI",
            job={
                "title": "Python 后端工程师",
                "company": "示例科技",
                "description": "要求熟悉 FastAPI",
            },
            action="polish",
        )



def test_polish_resume_section_wraps_invalid_ai_response(monkeypatch):  # 测试非法 AI 响应
    ai_service = importlib.import_module("api.services.ai_service")  # 导入服务模块

    response_error = getattr(ai_service, "AIServiceResponseError", None)  # 查找响应异常类型

    assert response_error is not None  # 当前应因异常类型尚未定义而失败

    config_values = iter(  # 准备完整的模拟配置
        ["test-api-key", "https://example.com/v1", "test-model"]
    )

    monkeypatch.setattr(  # 替换真实配置读取
        ai_service,
        "get_config_value",
        lambda *names: next(config_values),
    )

    fake_client = SimpleNamespace(  # 创建返回非法内容的假客户端
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=lambda **kwargs: SimpleNamespace(
                    choices=[
                        SimpleNamespace(
                            message=SimpleNamespace(
                                content="这不是合法 JSON"
                            )
                        )
                    ]
                )
            )
        )
    )

    monkeypatch.setattr(  # 禁止调用真实网络
        ai_service,
        "OpenAI",
        lambda **kwargs: fake_client,
    )

    with pytest.raises(response_error, match="AI 返回内容无法解析"):  # 验证统一响应错误
        ai_service.polish_resume_section(
            selected_text="负责后端接口开发",
            resume_content="熟悉 Python 和 FastAPI",
            job={
                "title": "Python 后端工程师",
                "company": "示例科技",
                "description": "要求熟悉 FastAPI",
            },
            action="polish",
        )


def test_parse_resume_polish_response_rejects_missing_polished_text():  # 测试缺少润色文本
    ai_service = importlib.import_module("api.services.ai_service")  # 导入服务模块

    raw_response = """{
        "reason": "修改了表达方式",
        "matched_keywords": ["FastAPI"]
    }"""  # 模拟缺少 polished_text 的合法 JSON

    with pytest.raises(  # 验证解析函数拒绝不完整响应
        ai_service.AIServiceResponseError,
        match="polished_text",
    ):
        ai_service.parse_resume_polish_response(raw_response)