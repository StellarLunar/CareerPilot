# 只放 Pydantic 请求体模型
from typing import Literal, Optional  # 导入固定值类型和可选类型

from pydantic import BaseModel, Field  # 导入 BaseModel，用来定义接口请求体模型


class ReviewStatusRequest(BaseModel):  # 定义人工筛选状态更新请求体
    status: str  # 接收新的人工筛选状态


class ApplicationStatusRequest(BaseModel):  # 定义投递状态更新请求体
    status: str  # 接收新的投递状态

    notes: Optional[str] = None  # 接收可选备注，不传则不修改备注


class BossAssistApplyRequest(BaseModel):  # 定义 BOSS 半自动投递辅助请求体
    assist_id: int  # 接收要继续执行的辅助投递记录 ID


class CookieContentRequest(BaseModel):
    content: str


class CrawlTaskCreateRequest(BaseModel):
    career_type_id: int = Field(gt=0)
    keyword: str = Field(min_length=1, max_length=100)
    city: str = Field(min_length=1, max_length=30)
    limit: int = Field(ge=1, le=30)
    risk_acknowledged: bool


class ResumeCreateRequest(BaseModel):  # 定义创建简历的请求体
    name: str  # 接收简历名称

    content: str  # 接收简历正文内容，第一版默认是 Markdown 文本

    content_format: str = "markdown"  # 接收简历内容格式，默认使用 markdown

    source: str = "manual"  # 接收简历来源，默认是手动录入

    notes: Optional[str] = None  # 接收可选备注，不传则为空


class ResumeUpdateRequest(BaseModel):  # 定义更新简历的请求体
    name: Optional[str] = None  # 接收可选简历名称，不传则不修改

    content: Optional[str] = None  # 接收可选简历正文，不传则不修改

    content_format: Optional[str] = None  # 接收可选内容格式，不传则不修改

    source: Optional[str] = None  # 接收可选简历来源，不传则不修改

    notes: Optional[str] = None  # 接收可选备注，不传则不修改


class ResumeDuplicateRequest(BaseModel):  # 定义复制简历时使用的请求体
    name: str  # 接收新版本名称


class ResumeSectionPolishRequest(BaseModel):  # 定义选中段落 AI 润色请求体
    selected_text: str  # 接收用户在简历中选中的原文

    action: Literal["polish"]  # 第一版只允许润色操作
