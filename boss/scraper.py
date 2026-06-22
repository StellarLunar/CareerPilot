import random  # 导入 random，用来生成随机等待时间
import time  # 导入 time，用来在请求之间暂停，避免访问过快
from urllib.parse import quote  # 导入 quote，用来把中文关键词编码成 URL 可用格式

from boss.browser import create_browser_page  # 导入创建浏览器页面的函数
from boss.cookies import apply_boss_cookies  # 导入 Cookie 注入函数
from boss.parser import parse_job_card  # 导入岗位卡片解析函数
from boss.parser import parse_job_detail_page  # 导入岗位详情页解析函数

def wait_like_human(min_seconds: float = 2.0, max_seconds: float = 5.0, control=None) -> None:  # 定义函数：模拟真人浏览时的随机等待
    seconds = random.uniform(min_seconds, max_seconds)  # 在最小秒数和最大秒数之间随机生成等待时间

    print(f"模拟真人等待 {seconds:.1f} 秒...")  # 打印等待时间，方便你观察采集节奏

    if control:
        control.sleep(seconds)
    else:
        time.sleep(seconds)  # 按随机秒数暂停程序

#长暂停函数
def long_rest_after_batch(batch_size: int, current_count: int, total_count: int, control=None) -> None:  # 定义函数：每采集一小批岗位后进行长暂停
    if current_count <= 0:  # 如果当前数量小于等于 0
        return  # 直接返回，不需要暂停

    if current_count >= total_count:  # 如果已经采集到本次任务的最后一个岗位
        return  # 直接返回，避免任务结束前还傻等一次

    if current_count % batch_size != 0:  # 如果当前数量还没有达到批次倍数
        return  # 直接返回，不触发长暂停

    seconds = random.uniform(45.0, 90.0)  # 在 45 到 90 秒之间随机生成长暂停时间

    print(f"已采集 {current_count} 个岗位，长暂停 {seconds:.1f} 秒...")  # 打印长暂停信息

    if control:
        control.sleep(seconds)
    else:
        time.sleep(seconds)  # 执行长暂停



#大暂停函数
def major_rest_after_batch(batch_size: int, current_count: int, total_count: int, control=None) -> None:  # 定义函数：每采集一大批岗位后进行更长暂停
    if current_count <= 0:  # 如果当前数量小于等于 0
        return  # 直接返回，不需要暂停

    if current_count >= total_count:  # 如果已经采集到本次任务的最后一个岗位
        return  # 直接返回，避免任务结束前还等待几分钟

    if current_count % batch_size != 0:  # 如果当前数量还没有达到大批次倍数
        return  # 直接返回，不触发大暂停

    seconds = random.uniform(180.0, 360.0)  # 在 3 到 6 分钟之间随机生成大暂停时间

    print(f"已采集 {current_count} 个岗位，进入大暂停 {seconds:.1f} 秒...")  # 打印大暂停信息

    if control:
        control.sleep(seconds)
    else:
        time.sleep(seconds)  # 执行大暂停


#滚动函数

def scroll_load_job_cards(page, target_count: int, max_scrolls: int = 20, control=None) -> None:  # 定义函数：滚动搜索页，尽量加载到目标数量的岗位卡片
    last_count = 0  # 记录上一次滚动后看到的岗位数量

    no_increase_count = 0  # 记录连续多少次滚动后岗位数量没有增加

    for scroll_index in range(max_scrolls):  # 最多滚动 max_scrolls 次，避免无限滚动
        if control:
            control.checkpoint()
        job_list = page.ele('xpath://ul[contains(@class, "rec-job-list")]', timeout=5)  # 获取岗位列表容器

        if not job_list:  # 如果没有找到岗位列表
            print("未找到岗位列表，停止滚动加载")  # 打印提示
            return  # 结束函数

        cards = job_list.eles('xpath:.//li[contains(@class, "job-card-box")]', timeout=5)  # 获取当前已加载的岗位卡片

        current_count = len(cards)  # 计算当前岗位卡片数量

        print(f"滚动前已加载 {current_count} 个岗位")  # 打印当前加载数量

        if current_count >= target_count:  # 如果当前数量已经达到目标数量
            print(f"已达到目标数量 {target_count}，停止滚动")  # 打印提示
            return  # 结束函数

        if current_count == last_count:  # 如果这次数量和上次一样
            no_increase_count += 1  # 连续无新增次数加一
        else:  # 如果这次数量比上次多
            no_increase_count = 0  # 清空连续无新增次数

        if no_increase_count >= 3:  # 如果连续 3 次滚动都没有新增岗位
            print("连续 3 次滚动没有新增岗位，停止滚动")  # 打印提示
            return  # 结束函数

        last_count = current_count  # 更新上一次岗位数量

        page.scroll.to_bottom()  # 滚动到页面底部，触发更多岗位加载

        wait_like_human(3.0, 6.0, control=control)  # 每次滚动后随机等待 3 到 6 秒，模拟真人浏览

def crawl_boss_jobs(
    cookie_path: str | None,
    keyword: str,
    city_code: str,
    limit: int,
    *,
    cookies: list[dict] | None = None,
    control=None,
    on_job=None,
    on_log=None,
    on_skip=None,
) -> list[dict]:  # 定义函数：采集 BOSS 岗位详情列表
    encoded_keyword = quote(keyword)  # 把中文关键词转换成 URL 编码

    search_url = f"https://www.zhipin.com/web/geek/job?query={encoded_keyword}&city={city_code}"  # 拼出 BOSS 搜索结果页 URL

    page = create_browser_page()  # 创建一个 DrissionPage 浏览器页面

    try:  # 开始 try，确保最后能关闭浏览器
        if cookies is None:
            apply_boss_cookies(page, cookie_path)  # 注入本地 BOSS Cookie
        else:
            page.get("https://www.zhipin.com/")
            for cookie in cookies:
                page.set.cookies(cookie)
            page.refresh()

        if control:
            control.checkpoint()
        if on_log:
            on_log("info", "page", "正在打开 BOSS 岗位搜索页")

        page.get(search_url)  # 打开 BOSS 搜索结果页

        page.wait.ele_displayed('xpath://ul[contains(@class, "rec-job-list")]', timeout=20)  # 等待岗位列表出现

        scroll_load_job_cards(page, target_count=limit, max_scrolls=20, control=control)  # 先滚动搜索页，尽量加载到 limit 个岗位卡片

        job_list = page.ele('xpath://ul[contains(@class, "rec-job-list")]', timeout=10)  # 获取岗位列表容器

        cards = job_list.eles('xpath:.//li[contains(@class, "job-card-box")]', timeout=10)  # 获取岗位卡片列表

        card_jobs = []  # 准备一个列表，用来保存从卡片解析出的基础岗位信息

        for card in cards[:limit]:  # 只遍历前 limit 个岗位卡片
            if control:
                control.checkpoint()
            try:
                card_job = parse_job_card(card)  # 解析当前岗位卡片
            except Exception as exc:
                if on_skip:
                    on_skip("岗位卡片解析失败", str(exc))
                continue

            if not card_job.get("job_url"):  # 如果当前卡片没有详情链接
                continue  # 跳过这个卡片

            card_jobs.append(card_job)  # 把有效卡片信息加入列表

        detail_jobs = []  # 准备一个列表，用来保存最终的详情页岗位数据

        for card_job in card_jobs:  # 遍历每一个基础岗位信息
            if control:
                control.checkpoint()
            job_url = card_job["job_url"]  # 取出岗位详情链接

            try:
                page.get(job_url)  # 打开岗位详情页
                page.wait.ele_displayed('xpath://body', timeout=20)  # 等待页面主体加载完成
                detail_job = parse_job_detail_page(page, job_url)  # 解析岗位详情页
            except Exception as exc:
                if on_skip:
                    on_skip(card_job.get("title", "岗位详情解析失败"), str(exc))
                continue

            detail_jobs.append(detail_job)  # 把解析结果加入最终列表
            if on_job:
                on_job(detail_job, len(detail_jobs), len(card_jobs))

            wait_like_human(6.0, 12.0, control=control)  # 每个详情页之间随机等待 6 到 12 秒，模拟真人阅读间隔

            long_rest_after_batch(batch_size=3, current_count=len(detail_jobs), total_count=len(card_jobs), control=control)  # 每采集 3 个岗位后暂停 45 到 90 秒

            major_rest_after_batch(batch_size=10, current_count=len(detail_jobs), total_count=len(card_jobs), control=control)  # 每采集 10 个岗位后暂停 3 到 6 分钟

        return detail_jobs  # 返回采集到的岗位详情列表

    finally:  # 无论成功还是失败都会执行这里
        page.quit()  # 关闭浏览器页面和相关进程
