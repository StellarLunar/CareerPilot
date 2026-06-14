#从岗位详情链接里提取岗位 ID
import re  # 导入 re 模块，用来通过正则表达式提取岗位 ID
from boss.cities import get_all_city_names  # 从 boss.cities 导入所有城市名，用来提纯岗位城市字段

def extract_job_id(job_url: str) -> str:  # 定义函数：从 BOSS 岗位详情链接中提取岗位唯一 ID
    if not job_url:  # 如果传入的链接为空
        return ""  # 返回空字符串，表示没有提取到 ID

    match = re.search(r"/job_detail/([^/?#]+)", job_url)  # 从链接中匹配 /job_detail/ 后面的那一段内容

    if not match:  # 如果没有匹配到岗位 ID
        return ""  # 返回空字符串，表示没有提取到 ID

    return match.group(1).replace(".html", "")  # 返回岗位 ID，并去掉末尾可能存在的 .html

#清洗文本
def clean_text(text: str) -> str:  # 定义函数：清洗页面里抓到的文本
    if not text:  # 如果文本为空、None 或其他假值
        return ""  # 返回空字符串，避免后面处理时报错

    text = re.sub(r"[\ue000-\uf8ff]", "", text)  # 删除网页字体图标字符，避免出现 \ue036 这类乱码

    lines = text.split("\n")  # 按换行切开文本，得到多行内容

    cleaned_lines = []  # 准备一个空列表，用来保存清洗后的每一行

    for line in lines:  # 遍历原始文本里的每一行
        cleaned_line = " ".join(line.split())  # 去掉首尾空格，并把多个连续空白压成一个空格

        if cleaned_line:  # 如果这一行清洗后不是空字符串
            cleaned_lines.append(cleaned_line)  # 把这一行加入结果列表

    return "\n".join(cleaned_lines)  # 用换行重新拼回完整文本并返回


#从一个岗位卡片元素里解析基础信息
def safe_ele_text(parent, locator: str) -> str:  # 定义函数：安全读取某个子元素的文本
    ele = parent.ele(locator, timeout=1)  # 在父元素里查找子元素，最多等待 1 秒

    if not ele:  # 如果没有找到这个子元素
        return ""  # 返回空字符串，避免程序报错

    return clean_text(ele.text)  # 读取元素文本，并用 clean_text 清洗后返回


def safe_ele_attr(parent, locator: str, attr_name: str) -> str:  # 定义函数：安全读取某个子元素的属性
    ele = parent.ele(locator, timeout=1)  # 在父元素里查找子元素，最多等待 1 秒

    if not ele:  # 如果没有找到这个子元素
        return ""  # 返回空字符串，避免程序报错

    value = ele.attr(attr_name)  # 读取指定属性，例如 href

    if not value:  # 如果属性值为空
        return ""  # 返回空字符串

    return str(value).strip()  # 把属性值转成字符串，去掉首尾空格后返回


def parse_job_card(card) -> dict:  # 定义函数：解析一个 BOSS 岗位卡片元素
    title = safe_ele_text(card, 'xpath:.//*[contains(@class, "job-name")]')  # 读取岗位名称

    salary = safe_ele_text(card, 'xpath:.//*[contains(@class, "salary")]')  # 读取薪资文本

    company = safe_ele_text(card, 'xpath:.//*[contains(@class, "company-name")]')  # 读取公司名称

    area = safe_ele_text(card, 'xpath:.//*[contains(@class, "job-area")]')  # 读取工作区域

    detail_url = safe_ele_attr(card, 'xpath:.//a[contains(@href, "/job_detail/")]', "href")  # 读取岗位详情链接

    job_id = extract_job_id(detail_url)  # 从详情链接里提取岗位唯一 ID

    return {  # 返回标准字典，后面会再转成 Job 模型
        "source": "boss",  # 标记数据来源是 BOSS
        "source_job_id": job_id,  # 保存岗位唯一 ID
        "title": title,  # 保存岗位名称
        "company": company,  # 保存公司名称
        "salary": salary,  # 保存薪资
        "city": area,  # 暂时把区域放到 city，后面再细分城市和区
        "job_url": detail_url,  # 保存岗位详情链接
    }  # 结束返回字典

#解析详情页
def parse_job_detail_page(page, job_url: str) -> dict:  # 定义函数：解析当前打开的 BOSS 岗位详情页
    title = safe_ele_text(page, 'xpath://h1')  # 读取详情页第一个 h1 文本，通常就是岗位标题

    salary = safe_ele_text(page, 'xpath://span[contains(@class, "salary")]')  # 读取详情页薪资

    job_banner_text = safe_ele_text(page, 'xpath://div[contains(@class, "job-banner")]')  # 读取岗位顶部区域文本

    job_meta = parse_job_meta_text(job_banner_text)  # 从岗位顶部区域解析城市、经验和学历

    sider_company_text = safe_ele_text(page, 'xpath://div[contains(@class, "sider-company")]')  # 读取右侧公司基础信息区域

    company_info = parse_sider_company_text(sider_company_text)  # 从右侧公司基础信息区域解析公司名、规模和行业

    company = company_info["company"]  # 从解析结果中取出公司名称

    description = safe_ele_text(page, 'xpath://div[contains(@class, "job-sec-text")]')  # 读取岗位描述正文

    job_id = extract_job_id(job_url)  # 从岗位链接中提取岗位唯一 ID

    return {  # 返回详情页解析结果
        "source": "boss",  # 标记数据来源是 BOSS
        "source_job_id": job_id,  # 保存岗位唯一 ID
        "title": title,  # 保存岗位标题
        "company": company,  # 保存公司名称
        "salary": salary,  # 保存薪资
        "city": job_meta["city"],  # 保存城市
        "experience": job_meta["experience"],  # 保存经验要求
        "education": job_meta["education"],  # 保存学历要求
        "company_size": company_info["company_size"],  # 保存公司规模
        "industry": company_info["industry"],  # 保存行业
        "description": description,  # 保存岗位描述
        "job_url": job_url,  # 保存岗位详情链接
    }  # 结束返回字典


def parse_sider_company_text(text: str) -> dict:  # 定义函数：从右侧公司信息区域文本中解析公司基础信息
    cleaned = clean_text(text)  # 先清洗公司信息区域的原始文本

    lines = cleaned.split("\n")  # 按行拆分公司信息文本

    useful_lines = []  # 准备一个列表，用来保存有效行

    for line in lines:  # 遍历每一行公司信息
        if line == "公司基本信息":  # 如果这一行是标题
            continue  # 跳过标题行

        if line == "查看全部职位":  # 如果这一行是按钮文案
            continue  # 跳过按钮行

        useful_lines.append(line)  # 把有效行加入列表

    company = useful_lines[0] if len(useful_lines) > 0 else ""  # 第一行通常是公司简称

    company_size = useful_lines[1] if len(useful_lines) > 1 else ""  # 第二行通常是公司规模

    industry = useful_lines[2] if len(useful_lines) > 2 else ""  # 第三行通常是行业

    return {  # 返回公司基础信息字典
        "company": company,  # 返回公司名称
        "company_size": company_size,  # 返回公司规模
        "industry": industry,  # 返回行业
    }  # 结束返回字典




def extract_clean_city(text: str) -> str:  # 定义函数：从混合文本中提取干净城市名
    cleaned = clean_text(text)  # 先清洗输入文本

    city_names = get_all_city_names()  # 获取 BOSS 城市接口返回的所有城市名

    for city_name in city_names:  # 遍历城市名列表，列表已经按长度倒序排列
        if city_name and city_name in cleaned:  # 如果当前城市名出现在文本中
            return city_name  # 返回匹配到的城市名

    return cleaned.strip()  # 如果没有匹配到城市名，就返回原文本



#——————————————————————————————————————————————

def parse_job_meta_text(text: str) -> dict:  # 定义函数：从岗位顶部区域文本中解析城市、经验、学历
    cleaned = clean_text(text)  # 先清洗岗位顶部区域文本

    city = ""  # 初始化城市为空字符串

    experience = ""  # 初始化经验要求为空字符串

    education = ""  # 初始化学历要求为空字符串

    known_educations = ["学历不限", "中专/中技", "高中", "大专", "本科", "硕士", "博士"]  # 定义常见学历关键词

    known_experiences = ["经验不限", "在校/应届", "1年以内", "1-3年", "3-5年", "5-10年", "10年以上"]  # 定义常见经验关键词

    for edu in known_educations:  # 遍历所有学历关键词
        if edu in cleaned:  # 如果顶部文本里包含这个学历关键词
            education = edu  # 保存学历要求
            break  # 找到后停止继续查找

    for exp in known_experiences:  # 遍历所有经验关键词
        if exp in cleaned:  # 如果顶部文本里包含这个经验关键词
            experience = exp  # 保存经验要求
            break  # 找到后停止继续查找

    meta_line = ""  # 初始化承载“城市经验学历”的那一行为空

    for line in cleaned.split("\n"):  # 遍历清洗后的每一行文本
        if education and education in line:  # 如果这一行包含学历要求
            meta_line = line  # 认为这一行就是岗位元信息行
            break  # 找到后停止循环

    if meta_line:  # 如果找到了岗位元信息行
        city = meta_line  # 先把整行赋值给城市，后面逐步删掉经验和学历

        if experience:  # 如果识别到了经验要求
            city = city.replace(experience, "")  # 从城市文本里删除经验要求

        if education:  # 如果识别到了学历要求
            city = city.replace(education, "")  # 从城市文本里删除学历要求

        city = extract_clean_city(city)  # 从混合城市文本中提取干净城市名

    return {  # 返回岗位元信息字典
        "city": city,  # 返回城市
        "experience": experience,  # 返回经验要求
        "education": education,  # 返回学历要求
    }  # 结束返回字典