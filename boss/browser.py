#创建一个 DrissionPage 浏览器页面

from DrissionPage import ChromiumPage  # 从 DrissionPage 导入 ChromiumPage，用来控制 Chromium 浏览器页面


def create_browser_page() -> ChromiumPage:  # 定义函数：创建并返回一个浏览器页面对象
    page = ChromiumPage()  # 创建 ChromiumPage 实例，DrissionPage 会启动或接管浏览器
    page.set.timeouts(base=30)  # 设置基础等待超时时间为 30 秒，避免页面慢时太快失败
    page.set.window.max()  # 把浏览器窗口最大化，尽量模拟正常人工浏览
    page.set.user_agent(  # 设置浏览器 User-Agent，降低默认自动化特征
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "  # 声明系统环境是 Windows 10 64 位
        "AppleWebKit/537.36 (KHTML, like Gecko) "  # 声明浏览器内核兼容 WebKit
        "Chrome/145.0.0.0 Safari/537.36"  # 声明 Chrome 浏览器版本
    )  # 结束 User-Agent 设置
    return page  # 返回创建好的浏览器页面对象