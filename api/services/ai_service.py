import json  # 导入 JSON 解析工具

from openai import OpenAI  # 导入 OpenAI-compatible 客户端

from api.config import (  # 导入 AI 配置名称和读取函数
    AI_API_KEY_NAMES,
    AI_BASE_URL_NAMES,
    AI_MODEL_NAMES,
    get_config_value,
)


class AIServiceConfigurationError(Exception):  # 定义 AI 配置缺失异常
    pass  # 暂时不添加额外行为

class AIServiceCallError(Exception):  # 定义 AI 调用失败异常
    pass  # 暂时不添加额外行为

class AIServiceResponseError(Exception):  # 定义 AI 返回内容异常
    pass  # 暂时不添加额外行为


def build_resume_polish_prompt(  # 定义简历选中段落润色提示词函数
    selected_text: str,  # 接收用户选中的原文
    resume_content: str,  # 接收完整简历上下文
    job: dict,  # 接收目标岗位信息
) -> str:
    lines = [  # 创建提示词行列表
        "你是一名专业的求职简历润色顾问。",  # 设置 AI 角色
        "请结合完整简历和目标岗位 JD 润色选中的原文。",  # 说明任务
        "只能优化表达，不得虚构候选人的经历、技能或成果。",  # 禁止虚构内容
        "请只返回 JSON，不要返回 Markdown 或解释性文字。",  # 限制 AI 输出格式
        "JSON 字段必须包含 polished_text、reason、matched_keywords。",  # 规定返回字段
        "polished_text 和 reason 必须是字符串。",  # 规定文本字段类型
        "matched_keywords 必须是字符串数组。",  # 规定关键词字段类型
        "",  # 添加空行分隔
        "【选中的原文】",  # 标记原文区域
        selected_text,  # 写入选中的原文
        "",  # 添加空行分隔
        "【完整简历】",  # 标记完整简历区域
        resume_content,  # 写入完整简历
        "",  # 添加空行分隔
        "【目标岗位】",  # 标记岗位基本信息区域
        f"岗位名称：{job.get('title') or ''}",  # 写入岗位名称
        f"公司名称：{job.get('company') or ''}",  # 写入公司名称
        "",  # 添加空行分隔
        "【岗位 JD】",  # 标记岗位 JD 区域
        job.get("description") or "",  # 写入岗位描述
    ]

    return "\n".join(lines)  # 拼接并返回完整提示词


def parse_resume_polish_response(raw_response: str) -> dict:  # 定义 AI 润色响应解析函数
    cleaned = raw_response.strip()  # 清理响应首尾空白

    if cleaned.startswith("```json"):  # 判断是否以 JSON 代码块开头
        cleaned = cleaned.removeprefix("```json").strip()  # 删除 JSON 代码块标记

    if cleaned.startswith("```"):  # 判断是否以普通代码块开头
        cleaned = cleaned.removeprefix("```").strip()  # 删除普通代码块标记

    if cleaned.endswith("```"):  # 判断是否以代码块结尾
        cleaned = cleaned.removesuffix("```").strip()  # 删除结尾代码块标记

    result = json.loads(cleaned)  # 将 JSON 文本解析成字典

    polished_text = str(result.get("polished_text", "")).strip()  # 读取并清理润色文本

    if not polished_text:  # 判断核心结果是否缺失
        raise AIServiceResponseError(  # 抛出明确的响应异常
            "AI 返回内容缺少 polished_text"
        )

    reason = str(result.get("reason", "")).strip()  # 读取并清理修改理由

    matched_keywords = result.get("matched_keywords", [])  # 读取匹配关键词

    return {  # 返回验证后的统一字段
        "polished_text": polished_text,
        "reason": reason,
        "matched_keywords": matched_keywords,
    }

def polish_resume_section(  # 定义简历选中段落润色服务
    selected_text: str,  # 接收用户选中的原文
    resume_content: str,  # 接收完整简历内容
    job: dict,  # 接收目标岗位信息
    action: str,  # 接收操作类型
) -> dict:
    api_key = get_config_value(*AI_API_KEY_NAMES)  # 读取 AI API Key

    base_url = get_config_value(*AI_BASE_URL_NAMES)  # 读取 AI 接口地址

    model = get_config_value(*AI_MODEL_NAMES)  # 读取 AI 模型名称


    if not api_key:  # 判断 API Key 是否缺失
        raise AIServiceConfigurationError("AI_API_KEY 未配置")  # 抛出明确配置错误

    if not base_url:  # 判断 AI 接口地址是否缺失
        raise AIServiceConfigurationError("AI_BASE_URL 未配置")

    if not model:  # 判断 AI 模型名称是否缺失
        raise AIServiceConfigurationError("AI_MODEL 未配置")

    prompt = build_resume_polish_prompt(  # 构建润色提示词
        selected_text=selected_text,
        resume_content=resume_content,
        job=job,
    )

    try:  # 开始创建客户端并调用 DeepSeek
        client = OpenAI(api_key=api_key, base_url=base_url)  # 创建兼容客户端

        completion = client.chat.completions.create(  # 发起聊天补全请求
            model=model,  # 指定模型
            messages=[
                {
                    "role": "system",
                    "content": "你只输出合法 JSON，不输出 Markdown。",
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            temperature=0.2,  # 降低随机性
        )

    except Exception as exc:  # 捕获客户端和模型调用异常
        raise AIServiceCallError(f"AI 调用失败: {exc}") from exc  # 转换成统一异常

    raw_response = completion.choices[0].message.content or ""  # 读取 AI 原始响应

    try:  # 尝试解析 AI 返回内容
        parsed_result = parse_resume_polish_response(raw_response)  # 解析结构化响应

    except json.JSONDecodeError as exc:  # 捕获非法 JSON
        raise AIServiceResponseError(  # 转换成统一响应异常
            f"AI 返回内容无法解析: {raw_response}"
        ) from exc  # 解析结构化响应

    return {  # 返回统一的润色结果
        "original_text": selected_text,
        "polished_text": parsed_result["polished_text"],
        "reason": parsed_result["reason"],
        "matched_keywords": parsed_result["matched_keywords"],
        "model": model,
    }    