# 只放 Pydantic 请求体模型
from typing import Optional  # 导入 Optional，用来表示可选字段

from pydantic import BaseModel  # 导入 BaseModel，用来定义接口请求体模型


class ReviewStatusRequest(BaseModel):  # 定义人工筛选状态更新请求体
    status: str  # 接收新的人工筛选状态


class ApplicationStatusRequest(BaseModel):  # 定义投递状态更新请求体
    status: str  # 接收新的投递状态

    notes: Optional[str] = None  # 接收可选备注，不传则不修改备注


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