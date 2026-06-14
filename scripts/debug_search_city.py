#根据城市BOSS 城市代码来进行搜索


import sys  # 导入 sys，用来临时修改 Python 的模块搜索路径
from pathlib import Path  # 导入 Path，用来计算项目根目录
from urllib.parse import quote  # 导入 quote，用来把中文关键词编码成 URL 可用格式


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录，也就是 scripts 文件夹的上一级
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 搜索路径，让脚本能导入项目模块


from boss.browser import create_browser_page  # 从 boss.browser 导入创建浏览器页面的函数
from boss.cookies import apply_boss_cookies  # 从 boss.cookies 导入 Cookie 注入函数
from boss.parser import parse_job_card  # 从 boss.parser 导入岗位卡片解析函数
from boss.parser import parse_job_detail_page  # 从 boss.parser 导入岗位详情页解析函数


COOKIE_PATH = PROJECT_ROOT / "data" / "cookies" / "boss_cookies.json"  # 拼出 BOSS Cookie 文件的完整路径


def main() -> None:  # 定义主函数，负责验证城市筛选是否生效
    keyword = "数据分析"  # 设置测试关键词

    city_code = "101280600"  # 设置测试城市代码，101280600 是深圳

    encoded_keyword = quote(keyword)  # 把中文关键词转换成 URL 编码

    search_url = f"https://www.zhipin.com/web/geek/job?query={encoded_keyword}&city={city_code}"  # 拼出搜索页 URL

    print(f"准备访问搜索页: {search_url}")  # 打印准备访问的搜索 URL

    page = create_browser_page()  # 创建浏览器页面

    apply_boss_cookies(page, str(COOKIE_PATH))  # 注入 BOSS Cookie

    page.get(search_url)  # 打开搜索结果页

    print(f"页面实际 URL: {page.url}")  # 打印页面实际 URL，检查 BOSS 有没有改写城市参数

    page.wait.ele_displayed('xpath://ul[contains(@class, "rec-job-list")]', timeout=20)  # 等待岗位列表出现

    job_list = page.ele('xpath://ul[contains(@class, "rec-job-list")]', timeout=10)  # 获取岗位列表容器

    cards = job_list.eles('xpath:.//li[contains(@class, "job-card-box")]', timeout=10)  # 获取岗位卡片列表

    print(f"找到岗位卡片: {len(cards)} 个")  # 打印岗位卡片数量

    job_urls = []  # 准备一个列表，用来保存详情页链接字符串

    for card in cards[:5]:  # 只读取前 5 个岗位卡片
        card_job = parse_job_card(card)  # 解析岗位卡片

        job_url = card_job.get("job_url", "")  # 从卡片结果里取详情页链接

        if job_url:  # 如果详情页链接不为空
            job_urls.append(job_url)  # 把链接保存到列表里

    for job_url in job_urls:  # 遍历刚才保存好的详情页链接字符串
        page.get(job_url)  # 打开岗位详情页

        page.wait.ele_displayed('xpath://body', timeout=20)  # 等待详情页主体加载完成

        detail_job = parse_job_detail_page(page, job_url)  # 解析详情页数据

        title = detail_job.get("title", "")  # 取出岗位标题

        company = detail_job.get("company", "")  # 取出公司名称

        city = detail_job.get("city", "")  # 取出实际城市

        print(f"{title} | {company} | {city} | {job_url}")  # 打印实际解析到的城市

    input("按回车关闭浏览器...")  # 暂停，方便你观察页面

    page.quit()  # 关闭浏览器


if __name__ == "__main__":  # 判断当前文件是不是被直接运行
    main()  # 如果是直接运行，就执行主函数