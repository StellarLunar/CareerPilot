#打印详情页里几个可能的文本区域，帮我们看页面结构

import sys  # 导入 sys，用来临时修改 Python 的模块搜索路径
from pathlib import Path  # 导入 Path，用来计算项目根目录
from urllib.parse import quote  # 导入 quote，用来把中文关键词编码成 URL 可用格式


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录，也就是 scripts 文件夹的上一级
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 搜索路径，让脚本能导入 boss 模块


from boss.browser import create_browser_page  # 从 boss.browser 导入创建浏览器页面的函数
from boss.cookies import apply_boss_cookies  # 从 boss.cookies 导入 Cookie 注入函数
from boss.parser import parse_job_card  # 从 boss.parser 导入岗位卡片解析函数


COOKIE_PATH = PROJECT_ROOT / "data" / "cookies" / "boss_cookies.json"  # 拼出 BOSS Cookie 文件的完整路径


def show_text(page, locator: str, label: str) -> None:  # 定义函数：尝试读取某个定位符的文本
    ele = page.ele(locator, timeout=2)  # 根据定位符查找页面元素，最多等待 2 秒

    if not ele:  # 如果没有找到元素
        print(f"{label}: 未找到")  # 打印未找到
        return  # 结束当前函数

    print(f"{label}: {ele.text}")  # 打印找到元素的文本内容


def main() -> None:  # 定义主函数，负责调试详情页文本
    keyword = "数据分析"  # 设置测试搜索关键词

    encoded_keyword = quote(keyword)  # 把中文关键词转换成 URL 编码

    search_url = f"https://www.zhipin.com/web/geek/job?query={encoded_keyword}&city=101280600"  # 拼出深圳的 BOSS 搜索结果页 URL

    page = create_browser_page()  # 创建一个 DrissionPage 浏览器页面

    apply_boss_cookies(page, str(COOKIE_PATH))  # 把本地 Cookie 注入浏览器页面

    page.get(search_url)  # 打开 BOSS 搜索结果页

    page.wait.ele_displayed('xpath://ul[contains(@class, "rec-job-list")]', timeout=20)  # 等待岗位列表出现

    job_list = page.ele('xpath://ul[contains(@class, "rec-job-list")]', timeout=10)  # 获取岗位列表容器

    cards = job_list.eles('xpath:.//li[contains(@class, "job-card-box")]', timeout=10)  # 获取岗位列表里的所有岗位卡片

    first_job = parse_job_card(cards[0])  # 解析第一个岗位卡片

    job_url = first_job["job_url"]  # 从第一个岗位卡片里取出详情页链接

    page.get(job_url)  # 打开岗位详情页

    page.wait.ele_displayed('xpath://body', timeout=20)  # 等待页面主体加载完成

    show_text(page, 'xpath://h1', "h1")  # 尝试打印页面第一个 h1

    show_text(page, 'xpath://div[contains(@class, "job-banner")]', "job-banner")  # 尝试打印 job-banner 区域

    show_text(page, 'xpath://div[contains(@class, "job-primary")]', "job-primary")  # 尝试打印 job-primary 区域

    show_text(page, 'xpath://div[contains(@class, "info-primary")]', "info-primary")  # 尝试打印 info-primary 区域

    show_text(page, 'xpath://div[contains(@class, "company-info")]', "company-info")  # 尝试打印 company-info 区域

    show_text(page, 'xpath://a[contains(@href, "/gongsi/")]', "company-link")  # 尝试打印公司主页链接元素文本

    show_text(page, 'xpath://div[contains(@class, "sider-company")]', "sider-company")  # 尝试打印右侧公司信息区域

    show_text(page, 'xpath://div[contains(@class, "company-card")]', "company-card")  # 尝试打印公司卡片区域

    show_text(page, 'xpath://div[contains(@class, "job-detail-company")]', "job-detail-company")  # 尝试打印岗位详情里的公司区域

    show_text(page, 'xpath://h3[contains(text(), "公司")]//following::div[1]', "after-company-title")  # 尝试打印“公司”标题后面的第一个区域

    input("按回车关闭浏览器...")  # 暂停程序，方便你观察浏览器页面

    page.quit()  # 关闭浏览器页面和相关进程


if __name__ == "__main__":  # 判断当前文件是不是被直接运行
    main()  # 如果是直接运行，就执行 main 函数