#解析cookie并做检查

import json  # 导入 json 模块，用来读取 cookies.json 文件
from pathlib import Path  # 导入 Path，用来更安全地处理文件路径


REQUIRED_COOKIE_NAMES = {"__zp_stoken__", "zp_at", "wt2", "bst"}  # 定义 BOSS 采集通常需要的关键 Cookie 名称


def load_boss_cookies(cookie_path: str) -> list[dict]:  # 定义函数：传入 Cookie 文件路径，返回 Cookie 列表
    path = Path(cookie_path)  # 把字符串路径转换成 Path 对象，方便后面检查文件是否存在

    if not path.exists():  # 如果 Cookie 文件不存在
        raise FileNotFoundError(f"Cookie 文件不存在: {path}")  # 抛出明确错误，告诉用户缺少哪个文件

    raw_text = path.read_text(encoding="utf-8")  # 用 UTF-8 编码读取整个 Cookie 文件内容

    cookies = json.loads(raw_text)  # 把 JSON 字符串解析成 Python 对象

    if not isinstance(cookies, list):  # 如果解析出来的不是列表
        raise ValueError("Cookie 文件格式错误：顶层必须是列表")  # 抛出格式错误

    cookie_names = {cookie.get("name") for cookie in cookies if isinstance(cookie, dict)}  # 提取所有 Cookie 的 name 字段

    missing_names = REQUIRED_COOKIE_NAMES - cookie_names  # 计算缺少哪些关键 Cookie

    if missing_names:  # 如果存在缺少的关键 Cookie
        missing_text = ", ".join(sorted(missing_names))  # 把缺少的 Cookie 名称拼成可读字符串
        raise ValueError(f"Cookie 缺少关键字段: {missing_text}")  # 抛出明确错误，方便你重新导出 Cookie

    return cookies  # 返回通过检查的 Cookie 列表



#把 Cookie 注入到浏览器页面里
def apply_boss_cookies(page, cookie_path: str) -> list[dict]:  # 定义函数：把 Cookie 文件加载到浏览器页面里，并返回 Cookie 列表
    cookies = load_boss_cookies(cookie_path)  # 先复用已有函数读取并校验 Cookie 文件

    page.get("https://www.zhipin.com/")  # 先打开 BOSS 域名，让浏览器进入正确站点后再设置 Cookie

    for cookie in cookies:  # 遍历 Cookie 文件里的每一条 Cookie
        page.set.cookies(cookie)  # 把这一条 Cookie 注入到当前浏览器页面中

    page.refresh()  # 刷新页面，让刚注入的 Cookie 生效

    return cookies  # 返回已经加载的 Cookie 列表，方便调用方打印数量或继续检查
