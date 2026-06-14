#硬过滤规则

from dataclasses import dataclass  # 导入 dataclass，用来定义过滤配置和过滤结果
import json  # 导入 json，用来读取过滤规则配置文件
from pathlib import Path  # 导入 Path，用来处理配置文件路径


@dataclass  # 标记下面的类是数据类
class FilterConfig:  # 定义过滤配置
    allowed_cities: list[str]  # 允许的城市列表

    min_salary_k: int = 10  # 最低可接受薪资，单位 K

    blocked_title_words: list[str] | None = None  # 标题否决词列表

    blocked_description_words: list[str] | None = None  # 描述否决词列表

    blocked_educations: list[str] | None = None  # 不接受的学历要求

    blocked_experiences: list[str] | None = None  # 不接受的经验要求


@dataclass  # 标记下面的类是数据类
class FilterResult:  # 定义过滤结果
    passed: bool  # 是否通过过滤

    reasons: list[str]  # 过滤原因列表


def default_filter_config() -> FilterConfig:  # 定义函数：返回默认过滤配置
    return FilterConfig(  # 创建默认过滤配置
        allowed_cities=["深圳"],  # 默认只允许深圳

        min_salary_k=10,  # 默认最低薪资要求是 10K

        blocked_title_words=["销售", "客服", "电话", "地推", "主播"],  # 标题中出现这些词就拒绝

        blocked_description_words=["电话邀约", "电销", "外包", "培训贷", "贷款"],  # 描述中出现这些词就拒绝

        blocked_educations=["高中", "中专", "中技"],  # 学历要求出现这些就拒绝

        blocked_experiences=["5-10年", "10年以上"],  # 经验要求过高就拒绝
    )  # 默认过滤配置结束


def load_filter_config(config_path: str) -> FilterConfig:  # 定义函数：从 JSON 文件加载过滤配置
    path = Path(config_path)  # 把配置文件路径转换成 Path 对象

    if not path.exists():  # 如果配置文件不存在
        raise FileNotFoundError(f"过滤规则配置文件不存在: {path}")  # 抛出明确错误

    raw_text = path.read_text(encoding="utf-8")  # 用 UTF-8 读取配置文件内容

    data = json.loads(raw_text)  # 把 JSON 文本解析成 Python 字典

    return FilterConfig(  # 把字典内容转换成 FilterConfig 对象
        allowed_cities=data.get("allowed_cities", []),  # 读取允许城市列表

        min_salary_k=int(data.get("min_salary_k", 10)),  # 读取最低薪资要求

        blocked_title_words=data.get("blocked_title_words", []),  # 读取标题否决词

        blocked_description_words=data.get("blocked_description_words", []),  # 读取描述否决词

        blocked_educations=data.get("blocked_educations", []),  # 读取学历否决列表

        blocked_experiences=data.get("blocked_experiences", []),  # 读取经验否决列表
    )  # 返回过滤配置对象


def get_text(job: dict, key: str) -> str:  # 定义函数：安全读取岗位文本字段
    value = job.get(key, "")  # 从岗位字典中读取字段值

    if value is None:  # 如果字段值是 None
        return ""  # 返回空字符串

    return str(value).strip()  # 转成字符串并去掉首尾空格


def contains_any(text: str, words: list[str] | None) -> str:  # 定义函数：判断文本是否包含任意关键词
    if not words:  # 如果关键词列表为空
        return ""  # 返回空字符串，表示没有命中

    for word in words:  # 遍历关键词列表
        if word and word in text:  # 如果关键词非空并且出现在文本中
            return word  # 返回命中的关键词

    return ""  # 如果没有命中任何关键词，返回空字符串


def salary_max_k(salary: str) -> int:  # 定义函数：从薪资文本中提取最高薪资 K
    text = salary.upper().replace(" ", "")  # 把薪资文本转大写并去掉空格

    if "K" not in text:  # 如果薪资文本不包含 K
        return 0  # 返回 0，表示无法识别

    before_k = text.split("K")[0]  # 取 K 前面的部分

    if "-" in before_k:  # 如果是区间薪资，例如 10-15K
        max_text = before_k.split("-")[-1]  # 取区间右侧作为最高薪资
    else:  # 如果不是区间薪资
        max_text = before_k  # 直接使用 K 前面的数字

    if not max_text.isdigit():  # 如果最高薪资不是纯数字
        return 0  # 返回 0，表示无法识别

    return int(max_text)  # 返回最高薪资整数


def filter_job(job: dict, config: FilterConfig) -> FilterResult:  # 定义函数：过滤单个岗位
    reasons = []  # 创建拒绝原因列表

    title = get_text(job, "title")  # 读取岗位标题

    city = get_text(job, "city")  # 读取城市

    salary = get_text(job, "salary")  # 读取薪资

    education = get_text(job, "education")  # 读取学历要求

    experience = get_text(job, "experience")  # 读取经验要求

    description = get_text(job, "description")  # 读取岗位描述

    if config.allowed_cities and city not in config.allowed_cities:  # 如果岗位城市不在允许城市里
        reasons.append(f"城市不匹配: {city}")  # 添加城市不匹配原因

    blocked_title_word = contains_any(title, config.blocked_title_words)  # 检查标题是否包含否决词

    if blocked_title_word:  # 如果标题命中否决词
        reasons.append(f"标题包含否决词: {blocked_title_word}")  # 添加标题否决原因

    blocked_description_word = contains_any(description, config.blocked_description_words)  # 检查描述是否包含否决词

    if blocked_description_word:  # 如果描述命中否决词
        reasons.append(f"描述包含否决词: {blocked_description_word}")  # 添加描述否决原因

    blocked_education = contains_any(education, config.blocked_educations)  # 检查学历是否不符合

    if blocked_education:  # 如果学历命中不接受列表
        reasons.append(f"学历不符合: {blocked_education}")  # 添加学历不符合原因

    blocked_experience = contains_any(experience, config.blocked_experiences)  # 检查经验是否过高

    if blocked_experience:  # 如果经验命中过高列表
        reasons.append(f"经验要求过高: {blocked_experience}")  # 添加经验过高原因

    max_salary = salary_max_k(salary)  # 提取最高薪资

    if max_salary and max_salary < config.min_salary_k:  # 如果最高薪资低于最低薪资要求
        reasons.append(f"薪资过低: {salary}")  # 添加薪资过低原因

    return FilterResult(passed=len(reasons) == 0, reasons=reasons)  # 返回过滤结果