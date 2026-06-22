import json

import pytest

from api.services.apply_assist_service import (
    ApplyAssistBlockedError,
    build_greeting_prompt,
    is_blocked_boss_page,
    parse_greeting_response,
    try_fill_boss_greeting,
)


def test_build_greeting_prompt_contains_job_and_resume_context():
    prompt = build_greeting_prompt(
        job={
            "title": "前端开发",
            "company": "示例公司",
            "description": "需要 Vue 和 TypeScript",
        },
        resume={
            "content": "熟悉 Vue3、TypeScript 和接口联调",
        },
    )

    assert "前端开发" in prompt
    assert "示例公司" in prompt
    assert "需要 Vue 和 TypeScript" in prompt
    assert "熟悉 Vue3" in prompt
    assert "不虚构" in prompt
    assert "greeting_text" in prompt


def test_parse_greeting_response_accepts_json_code_block():
    raw_response = (
        "```json\n"
        + json.dumps(
            {
                "greeting_text": "您好，我熟悉 Vue3 和 TypeScript，希望有机会沟通这个岗位。",
            },
            ensure_ascii=False,
        )
        + "\n```"
    )

    result = parse_greeting_response(raw_response)

    assert result["greeting_text"].startswith("您好")


def test_parse_greeting_response_rejects_missing_text():
    with pytest.raises(ValueError, match="greeting_text"):
        parse_greeting_response(json.dumps({"message": "hello"}))


def test_try_fill_boss_greeting_opens_page_clicks_chat_and_inputs_text():
    page = FakePage(
        body_text="Python 后端工程师岗位详情",
        chat_button=FakeElement(),
        input_box=FakeElement(),
    )

    result = try_fill_boss_greeting(
        "https://www.zhipin.com/job_detail/test.html",
        "您好，我熟悉 FastAPI，期待沟通。",
        page_factory=lambda: page,
        cookie_applier=lambda target_page, cookie_path: [],
        sleep_func=lambda seconds: None,
    )

    assert page.opened_url == "https://www.zhipin.com/job_detail/test.html"
    assert page.chat_button.clicked is True
    assert page.input_box.input_text == "您好，我熟悉 FastAPI，期待沟通。"
    assert result["status"] == "filled"


def test_try_fill_boss_greeting_uses_cookie_provider_by_default(monkeypatch):
    page = FakePage(
        body_text="Python 后端工程师岗位详情",
        chat_button=FakeElement(),
        input_box=FakeElement(),
    )
    loaded = {"called": False}
    applied = []

    def fake_loader():
        loaded["called"] = True
        return ([{"name": "wt2", "value": "secret", "domain": ".zhipin.com"}], "database")

    monkeypatch.setattr("api.services.apply_assist_service.load_active_cookies", fake_loader)
    monkeypatch.setattr(
        "api.services.apply_assist_service.apply_cookie_list",
        lambda target_page, cookies: applied.extend(cookies),
    )

    result = try_fill_boss_greeting(
        "https://www.zhipin.com/job_detail/test.html",
        "您好，期待沟通。",
        page_factory=lambda: page,
        sleep_func=lambda seconds: None,
    )

    assert loaded["called"] is True
    assert applied[0]["name"] == "wt2"
    assert result["status"] == "filled"


def test_try_fill_boss_greeting_returns_manual_required_when_input_missing():
    page = FakePage(
        body_text="Python 后端工程师岗位详情",
        chat_button=FakeElement(),
        input_box=None,
    )

    result = try_fill_boss_greeting(
        "https://www.zhipin.com/job_detail/test.html",
        "您好，我熟悉 FastAPI，期待沟通。",
        page_factory=lambda: page,
        cookie_applier=lambda target_page, cookie_path: [],
        sleep_func=lambda seconds: None,
    )

    assert page.chat_button.clicked is True
    assert result["status"] == "manual_required"
    assert "输入框" in result["message"]


def test_try_fill_boss_greeting_blocks_empty_job_url():
    with pytest.raises(ApplyAssistBlockedError, match="岗位链接为空"):
        try_fill_boss_greeting(
            "",
            "您好，我熟悉 FastAPI，期待沟通。",
            page_factory=lambda: FakePage(),
            cookie_applier=lambda target_page, cookie_path: [],
        )


def test_try_fill_boss_greeting_blocks_login_or_verification_page():
    page = FakePage(body_text="请先登录后继续沟通")

    with pytest.raises(ApplyAssistBlockedError, match="登录"):
        try_fill_boss_greeting(
            "https://www.zhipin.com/job_detail/test.html",
            "您好，我熟悉 FastAPI，期待沟通。",
            page_factory=lambda: page,
            cookie_applier=lambda target_page, cookie_path: [],
            sleep_func=lambda seconds: None,
        )


def test_is_blocked_boss_page_returns_detected_reason():
    page = FakePage(body_text="当前页面需要安全验证")

    assert is_blocked_boss_page(page) == "安全验证"


def test_is_blocked_boss_page_allows_authenticated_page_with_login_copy():
    page = FakePage(body_text="消息 简历 张骏馥 个人中心 退出登录 切换身份后重新登录本页")

    assert is_blocked_boss_page(page) is None


def test_try_fill_boss_greeting_retries_when_body_element_is_stale():
    page = FakePage(
        body_text="Python 后端工程师岗位详情",
        chat_button=FakeElement(),
        input_box=FakeElement(),
        stale_body_reads=1,
    )

    result = try_fill_boss_greeting(
        "https://www.zhipin.com/job_detail/test.html",
        "您好，我熟悉 FastAPI，期待沟通。",
        page_factory=lambda: page,
        cookie_applier=lambda target_page, cookie_path: [],
        sleep_func=lambda seconds: None,
    )

    assert result["status"] == "filled"
    assert page.body_read_attempts == 2


class FakeWait:
    def __init__(self, page):
        self.page = page

    def ele_displayed(self, selector, timeout=0):
        self.page.waited_selector = selector


class FakeElement:
    def __init__(self, text="", text_reader=None):
        self._text = text
        self.text_reader = text_reader
        self.clicked = False
        self.input_text = None

    @property
    def text(self):
        if self.text_reader:
            return self.text_reader()
        return self._text

    def click(self):
        self.clicked = True

    def input(self, text):
        self.input_text = text

class FakePage:
    def __init__(self, body_text="", chat_button=None, input_box=None, stale_body_reads=0):
        self.body_text = body_text
        self.stale_body_reads = stale_body_reads
        self.body_read_attempts = 0
        self.body = FakeElement(text_reader=self.read_body_text)
        self.chat_button = chat_button
        self.input_box = input_box
        self.opened_url = None
        self.waited_selector = None
        self.wait = FakeWait(self)

    def read_body_text(self):
        self.body_read_attempts += 1
        if self.body_read_attempts <= self.stale_body_reads:
            raise RuntimeError("元素对象已失效")
        return self.body_text

    def get(self, url):
        self.opened_url = url

    def ele(self, selector, timeout=0):
        if selector == "xpath://body":
            return self.body
        if "立即沟通" in selector or "继续沟通" in selector:
            return self.chat_button
        if selector in {
            "xpath://textarea",
            'xpath://div[contains(@class, "chat-input")]//textarea',
            'xpath://div[contains(@class, "input-area")]//textarea',
            'xpath://div[@contenteditable="true"]',
        }:
            return self.input_box
        return None
