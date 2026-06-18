from api import schemas  # 导入请求模型模块


def test_resume_section_polish_request_accepts_valid_payload():  # 测试合法润色请求
    request_model = getattr(schemas, "ResumeSectionPolishRequest", None)  # 查找待实现的请求模型

    assert request_model is not None  # 当前应因模型尚未创建而失败

    payload = request_model(  # 构造合法请求
        selected_text="负责后端接口开发",  # 传入选中的简历文字
        action="polish",  # 指定润色操作
    )

    assert payload.selected_text == "负责后端接口开发"  # 验证文本被正确接收
    assert payload.action == "polish"  # 验证操作类型被正确接收