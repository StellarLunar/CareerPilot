import json  # 导入 JSON 工具，用来解析 AI 返回的结构化文本
import time  # 导入时间工具，用来在点击沟通入口后短暂停顿
from pathlib import Path  # 导入路径工具，用来定位 BOSS Cookie 文件

from openai import OpenAI  # 导入 OpenAI-compatible 客户端，用来调用 DeepSeek

from api.config import AI_API_KEY_NAMES, AI_BASE_URL_NAMES, AI_MODEL_NAMES, get_config_value  # 导入 AI 配置读取函数
from api.db import row_to_dict  # 导入 SQLite 行对象转字典函数
from api.services.cookie_service import apply_cookie_list, load_active_cookies
from boss.browser import create_browser_page  # 导入现有 DrissionPage 页面创建函数


PROJECT_ROOT = Path(__file__).resolve().parents[2]  # 计算项目根目录
COOKIE_PATH = PROJECT_ROOT / "data" / "cookies" / "boss_cookies.json"  # 定位 BOSS Cookie 文件

BLOCKED_PAGE_KEYWORDS = ("登录", "验证码", "安全验证", "账号异常", "请先登录")  # 定义必须停止的页面关键词
AUTHENTICATED_PAGE_KEYWORDS = ("退出登录", "个人中心")  # 定义已登录页面的可靠账号信号
CHAT_BUTTON_SELECTORS = (  # 定义 BOSS 沟通入口候选选择器
    'xpath://a[contains(text(), "立即沟通")]',
    'xpath://button[contains(text(), "立即沟通")]',
    'xpath://a[contains(text(), "继续沟通")]',
    'xpath://button[contains(text(), "继续沟通")]',
)
GREETING_INPUT_SELECTORS = (  # 定义 BOSS 打招呼语输入框候选选择器
    "xpath://textarea",
    'xpath://div[contains(@class, "chat-input")]//textarea',
    'xpath://div[contains(@class, "input-area")]//textarea',
    'xpath://div[@contenteditable="true"]',
)


class ApplyAssistBlockedError(Exception):  # 定义投递辅助被登录、验证或空链接阻断的异常
    pass


class ApplyAssistAutomationError(Exception):  # 定义投递辅助自动化过程异常
    pass


def build_greeting_prompt(job: dict, resume: dict) -> str:  # 构建 BOSS 打招呼语生成提示词
    lines = [  # 使用列表拼接提示词，便于后续维护每一段上下文
        "你是求职沟通助手，请根据岗位 JD 和候选人简历生成一条 BOSS 直聘打招呼语。",
        "只返回 JSON，不要返回 Markdown 或解释文字。",
        "JSON 字段必须包含 greeting_text。",
        "打招呼语长度控制在 80 到 160 个中文字符。",
        "语气自然、礼貌、像真实求职者。",
        "突出 1 到 3 个与 JD 匹配的技能或项目经验。",
        "不虚构简历里没有的经历、技能、学历或成果。",
        "不要出现“我是 AI”“根据 JD 分析”等字样。",
        "",
        "【岗位】",
        f"岗位名称：{job.get('title') or ''}",
        f"公司名称：{job.get('company') or ''}",
        f"岗位 JD：{job.get('description') or ''}",
        "",
        "【简历】",
        resume.get("content") or "",
    ]  # 提示词片段结束
    return "\n".join(lines)  # 返回完整提示词


def clean_json_text(text: str) -> str:  # 清理 AI 可能包裹的 Markdown JSON 代码块
    cleaned = text.strip()  # 去掉首尾空白
    if cleaned.startswith("```json"):  # 处理 ```json 开头
        cleaned = cleaned.removeprefix("```json").strip()
    if cleaned.startswith("```"):  # 处理普通代码块开头
        cleaned = cleaned.removeprefix("```").strip()
    if cleaned.endswith("```"):  # 处理代码块结尾
        cleaned = cleaned.removesuffix("```").strip()
    return cleaned  # 返回可交给 json.loads 的文本


def parse_greeting_response(raw_response: str) -> dict:  # 解析 AI 生成的打招呼语 JSON
    result = json.loads(clean_json_text(raw_response))  # 解析清理后的 JSON 文本
    greeting_text = str(result.get("greeting_text", "")).strip()  # 读取并清理打招呼语
    if not greeting_text:  # 如果核心字段为空，说明 AI 响应不符合契约
        raise ValueError("AI 返回内容缺少 greeting_text")
    return {"greeting_text": greeting_text}  # 返回统一结构


def generate_greeting(job: dict, resume: dict) -> dict:  # 调用 AI 生成 BOSS 打招呼语
    api_key = get_config_value(*AI_API_KEY_NAMES)  # 读取 AI API Key
    base_url = get_config_value(*AI_BASE_URL_NAMES)  # 读取 AI Base URL
    model = get_config_value(*AI_MODEL_NAMES)  # 读取 AI 模型名称

    if not api_key:  # 检查 API Key 是否存在
        raise ValueError("AI_API_KEY 未配置")
    if not base_url:  # 检查 Base URL 是否存在
        raise ValueError("AI_BASE_URL 未配置")
    if not model:  # 检查模型名称是否存在
        raise ValueError("AI_MODEL 未配置")

    client = OpenAI(api_key=api_key, base_url=base_url)  # 创建兼容 OpenAI 的客户端
    completion = client.chat.completions.create(  # 请求 AI 生成打招呼语
        model=model,
        messages=[
            {"role": "system", "content": "你只输出合法 JSON，不输出 Markdown。"},
            {"role": "user", "content": build_greeting_prompt(job, resume)},
        ],
        temperature=0.3,
    )
    parsed = parse_greeting_response(completion.choices[0].message.content or "")  # 解析 AI 返回结果
    return {"greeting_text": parsed["greeting_text"], "model": model}  # 返回统一结果


def insert_apply_assist(  # 写入打招呼语辅助投递记录
    cursor,
    job_id: int,
    resume_id: int | None,
    greeting_text: str,
    model: str | None,
) -> dict:
    cursor.execute(
        """
        INSERT INTO job_apply_assists (
            job_id,
            resume_id,
            greeting_text,
            assist_status,
            model
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (job_id, resume_id, greeting_text, "generated", model),
    )
    assist_id = cursor.lastrowid  # 读取新建记录 ID
    cursor.execute("SELECT * FROM job_apply_assists WHERE id = ?", (assist_id,))  # 查询新建记录
    return row_to_dict(cursor.fetchone())  # 返回新建记录


def update_apply_assist_status(  # 更新辅助投递记录状态
    cursor,
    assist_id: int,
    status: str,
    error_message: str | None = None,
) -> dict:
    cursor.execute(
        """
        UPDATE job_apply_assists
        SET assist_status = ?,
            error_message = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (status, error_message, assist_id),
    )
    cursor.execute("SELECT * FROM job_apply_assists WHERE id = ?", (assist_id,))  # 查询更新后的记录
    return row_to_dict(cursor.fetchone())  # 返回更新后的记录


def find_first_element(page, selectors: tuple[str, ...], timeout: int = 3):  # 按候选选择器查找第一个存在的页面元素
    for selector in selectors:  # 遍历候选选择器
        element = page.ele(selector, timeout=timeout)  # 使用 DrissionPage 查找元素
        if element:  # 找到元素时立即返回
            return element
    return None  # 所有选择器都找不到时返回空


def read_page_body_text(page, attempts: int = 3) -> str:  # 稳定读取页面 body 文本，处理 BOSS 动态刷新导致的元素失效
    last_error = None  # 保存最后一次读取异常
    for _ in range(attempts):  # 多次重新获取 body 元素
        try:
            body = page.ele("xpath://body", timeout=5)  # 读取页面 body 元素
            return body.text if body else ""  # 提取页面文本
        except Exception as exc:
            last_error = exc
            time.sleep(0.5)
    if last_error:  # 多次失败后抛出最后一次异常
        raise last_error
    return ""


def is_blocked_boss_page(page) -> str | None:  # 判断 BOSS 页面是否处于登录、验证或安全阻断状态
    body_text = read_page_body_text(page)  # 稳定提取页面文本
    if any(keyword in body_text for keyword in AUTHENTICATED_PAGE_KEYWORDS):  # 已登录页面也可能包含“重新登录”等说明文案
        return None  # 明确存在账号入口时不按通用登录文案误判
    for keyword in BLOCKED_PAGE_KEYWORDS:  # 遍历阻断关键词
        if keyword in body_text:  # 命中关键词说明不能继续自动化
            return keyword
    return None  # 未命中阻断关键词


def try_fill_boss_greeting(  # 打开 BOSS 页面并尝试填入打招呼语，但不自动发送
    job_url: str,
    greeting_text: str,
    page_factory=create_browser_page,
    cookie_applier=None,
    cookie_path: str = str(COOKIE_PATH),
    sleep_func=time.sleep,
) -> dict:
    if not job_url:  # 空链接无法进入 BOSS 岗位页
        raise ApplyAssistBlockedError("岗位链接为空，无法打开 BOSS 页面")

    try:  # 捕获浏览器自动化过程中的非预期异常
        page = page_factory()  # 创建或接管 DrissionPage 浏览器页面
        if cookie_applier is not None:  # 兼容测试或旧调用显式传入的文件 Cookie 注入器
            cookie_applier(page, cookie_path)
        else:
            cookies, _storage_source = load_active_cookies()  # 默认统一从数据库活动记录读取，失败时回退文件
            apply_cookie_list(page, cookies)
        page.get(job_url)  # 打开目标岗位页面

        if hasattr(page, "wait"):  # DrissionPage 页面具备 wait 对象
            page.wait.ele_displayed("xpath://body", timeout=20)  # 等待页面 body 可见

        blocked_reason = is_blocked_boss_page(page)  # 检测登录、验证、安全页
        if blocked_reason:  # 页面被阻断时停止自动化
            raise ApplyAssistBlockedError(f"BOSS 页面被阻断: {blocked_reason}")

        chat_button = find_first_element(page, CHAT_BUTTON_SELECTORS)  # 查找立即沟通或继续沟通入口
        if chat_button:  # 找到沟通入口时点击
            chat_button.click()
            sleep_func(2)

        input_box = find_first_element(page, GREETING_INPUT_SELECTORS, timeout=4)  # 查找可输入打招呼语的输入框
        if input_box:  # 找到输入框时只填入，不发送
            input_box.input(greeting_text)
            return {
                "status": "filled",
                "message": "已尝试填入打招呼语，请在 BOSS 页面人工确认后发送。",
            }

        return {
            "status": "manual_required",
            "message": "已打开 BOSS 页面，但未找到可填入的输入框，请手动复制粘贴。",
        }

    except ApplyAssistBlockedError:  # 阻断异常保持原样给路由层映射成 blocked
        raise
    except Exception as exc:  # 非预期异常统一包装成自动化失败
        raise ApplyAssistAutomationError(f"BOSS 半自动投递执行失败: {exc}") from exc
