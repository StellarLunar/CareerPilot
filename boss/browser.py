#创建一个 DrissionPage 浏览器页面

from DrissionPage import ChromiumOptions, ChromiumPage  # 从 DrissionPage 导入 Chromium 控制和配置对象


def create_browser_page(  # 定义函数：创建并返回一个浏览器页面对象
    page_class=ChromiumPage,
    options_class=ChromiumOptions,
):
    options = options_class()  # 创建 Chromium 启动配置
    options.auto_port()  # 使用独立调试端口，避免接管到已经断开的旧浏览器页面
    options.set_argument("--disable-gpu")  # 禁用 GPU，避免当前 Windows 环境下 GPU 进程崩溃
    options.set_argument("--disable-dev-shm-usage")  # 避免共享内存相关启动问题
    options.set_user_agent(  # 在启动配置里设置 User-Agent，降低默认自动化特征
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/145.0.0.0 Safari/537.36"
    )
    page = page_class(options)  # 创建 ChromiumPage 实例，DrissionPage 会启动独立浏览器
    page.set.timeouts(base=30)  # 设置基础等待超时时间为 30 秒，避免页面慢时太快失败
    page.set.window.max()  # 把浏览器窗口最大化，尽量模拟正常人工浏览
    page.set.user_agent(  # 设置浏览器 User-Agent，降低默认自动化特征
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "  # 声明系统环境是 Windows 10 64 位
        "AppleWebKit/537.36 (KHTML, like Gecko) "  # 声明浏览器内核兼容 WebKit
        "Chrome/145.0.0.0 Safari/537.36"  # 声明 Chrome 浏览器版本
    )  # 结束 User-Agent 设置
    return page  # 返回创建好的浏览器页面对象
