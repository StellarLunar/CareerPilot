#定义标准数据格式


from dataclasses import dataclass  # 从标准库导入 dataclass，用来快速定义数据结构


@dataclass  # 标记下面的类是一个数据类，Python 会自动生成初始化方法
class Job:  # 定义一个岗位数据模型，后面 BOSS 抓到的数据都要转成这个格式
    source: str  # 数据来源，例如 "boss"
    source_job_id: str  # 平台里的岗位唯一 ID，用来去重
    title: str  # 岗位名称，例如 "数据分析师"
    company: str  # 公司名称
    city: str = ""  # 城市，默认空字符串
    district: str = ""  # 区域，例如 "南山"
    salary: str = ""  # 薪资，例如 "15-25K"
    experience: str = ""  # 经验要求，例如 "3-5年"
    education: str = ""  # 学历要求，例如 "本科"
    description: str = ""  # 岗位详情描述
    job_url: str = ""  # 岗位详情链接
    company_url: str = ""  # 公司主页链接
    company_stage: str = ""  # 融资阶段，例如 "B轮"
    company_size: str = ""  # 公司规模，例如 "100-499人"
    industry: str = ""  # 所属行业
    recruiter_name: str = ""  # 招聘负责人姓名
    recruiter_title: str = ""  # 招聘负责人职位
    recruiter_active: str = ""  # 招聘负责人活跃状态