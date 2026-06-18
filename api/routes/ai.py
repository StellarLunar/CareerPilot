# AI 配置检查、AI 评估、AI 评估历史 当前启用简历和某个岗位 JD 做 AI 匹配，并保存结果

import json  # 导入 json，用来解析 AI 返回内容和处理 JSON 字符串

from fastapi import APIRouter, HTTPException  # 导入路由器和接口异常

from openai import OpenAI  # 导入 OpenAI 客户端，用来调用 DeepSeek 兼容接口

from api.config import AI_API_KEY_NAMES, AI_BASE_URL_NAMES, AI_MODEL_NAMES, get_config_value, mask_secret  # 导入 AI 配置读取能力

from api.db import get_db_connection, row_to_dict  # 导入数据库连接和行转换函数

from api.schemas import ResumeSectionPolishRequest  # 导入简历段落润色请求模型

from api.services.ai_service import (  # 导入简历段落润色服务和异常类型
    AIServiceCallError,
    AIServiceConfigurationError,
    AIServiceResponseError,
    polish_resume_section,
)

router = APIRouter(tags=["ai"])  # 创建 AI 路由器


def clean_ai_json_text(text: str) -> str:  # 定义函数，用来清理 AI 返回的 JSON 文本
    cleaned = text.strip()  # 去掉 AI 返回内容首尾的空白字符

    if cleaned.startswith("```json"):  # 判断内容是否以 ```json 代码块开头
        cleaned = cleaned.removeprefix("```json").strip()  # 去掉开头的 ```json 标记

    if cleaned.startswith("```"):  # 判断内容是否以普通代码块开头
        cleaned = cleaned.removeprefix("```").strip()  # 去掉开头的 ``` 标记

    if cleaned.endswith("```"):  # 判断内容是否以代码块结尾
        cleaned = cleaned.removesuffix("```").strip()  # 去掉结尾的 ``` 标记

    return cleaned  # 返回清理后的 JSON 文本


def build_job_ai_prompt(job: dict) -> str:  # 定义函数，用来把岗位信息拼成 AI 提示词
    lines = [  # 创建提示词行列表，避免用大段字符串不好维护
        "你是一个求职岗位筛选助手。",  # 告诉 AI 它的角色
        "请根据下面的岗位信息，判断这个岗位是否值得候选人进一步查看。",  # 告诉 AI 任务目标
        "请只返回 JSON，不要返回 Markdown，不要返回解释性文字。",  # 强制 AI 只返回 JSON
        "JSON 字段必须包含 score、summary、risks、suggestions。",  # 规定 JSON 必须包含的字段
        "score 必须是 0 到 100 的整数。",  # 规定 score 的范围和类型
        "summary 必须是一个字符串。",  # 规定 summary 的类型
        "risks 必须是字符串数组。",  # 规定 risks 的类型
        "suggestions 必须是字符串数组。",  # 规定 suggestions 的类型
        "",  # 加一个空行，让提示词更清晰
        "【岗位基本信息】",  # 标记岗位基本信息区域
        f"岗位名称：{job.get('title') or ''}",  # 写入岗位名称
        f"公司名称：{job.get('company') or ''}",  # 写入公司名称
        f"薪资范围：{job.get('salary') or ''}",  # 写入薪资范围
        f"工作城市：{job.get('city') or ''}",  # 写入工作城市
        f"经验要求：{job.get('experience') or ''}",  # 写入经验要求
        f"学历要求：{job.get('education') or ''}",  # 写入学历要求
        f"公司规模：{job.get('company_size') or ''}",  # 写入公司规模
        f"所属行业：{job.get('industry') or ''}",  # 写入所属行业
        "",  # 加一个空行，让岗位详情和基本信息分开
        "【岗位详情】",  # 标记岗位详情区域
        job.get("description") or "",  # 写入完整岗位描述
    ]  # 提示词行列表结束

    return "\n".join(lines)  # 用换行符拼成最终提示词


def build_resume_match_prompt(resume: dict, job: dict) -> str:  # 定义函数，用来构建简历和岗位 JD 的匹配提示词
    lines = [  # 创建提示词行列表，方便维护多段文本
        "你是一个专业的求职简历匹配顾问。",  # 告诉 AI 当前角色
        "请根据候选人简历和目标岗位 JD，判断这份简历与岗位的匹配程度。",  # 告诉 AI 任务目标
        "请只返回 JSON，不要返回 Markdown，不要返回解释性文字。",  # 要求 AI 只输出 JSON
        "JSON 字段必须包含 score、grade、match_summary、strengths、risks、rewrite_suggestions。",  # 规定必须返回的字段
        "score 必须是 0 到 100 的整数。",  # 规定 score 类型和范围
        "grade 必须是 A、B、C、D、F 之一。",  # 规定 grade 可选值
        "match_summary 必须是一个字符串，用 1 到 3 句话总结整体匹配情况。",  # 规定总结字段
        "strengths 必须是字符串数组，列出简历中已经匹配 JD 的优势。",  # 规定优势字段
        "risks 必须是字符串数组，列出简历和 JD 之间的缺口或风险。",  # 规定风险字段
        "rewrite_suggestions 必须是字符串数组，列出应该如何针对该 JD 修改简历。",  # 规定改写建议字段
        "不要虚构候选人经历，只能基于原简历内容提出表达优化建议。",  # 限制 AI 不得编造经历
        "",  # 添加空行分隔说明和数据
        "【当前启用简历】",  # 标记简历区域
        resume.get("content") or "",  # 写入当前启用简历正文
        "",  # 添加空行分隔简历和岗位
        "【目标岗位基本信息】",  # 标记岗位基本信息区域
        f"岗位名称：{job.get('title') or ''}",  # 写入岗位名称
        f"公司名称：{job.get('company') or ''}",  # 写入公司名称
        f"薪资范围：{job.get('salary') or ''}",  # 写入薪资范围
        f"工作城市：{job.get('city') or ''}",  # 写入工作城市
        f"经验要求：{job.get('experience') or ''}",  # 写入经验要求
        f"学历要求：{job.get('education') or ''}",  # 写入学历要求
        f"公司规模：{job.get('company_size') or ''}",  # 写入公司规模
        f"所属行业：{job.get('industry') or ''}",  # 写入所属行业
        "",  # 添加空行分隔基本信息和 JD
        "【目标岗位 JD】",  # 标记岗位 JD 区域
        job.get("description") or "",  # 写入完整岗位描述
    ]  # 提示词行列表结束

    return "\n".join(lines)  # 把提示词行列表拼成完整提示词

@router.get("/api/ai/config")  # 定义 AI 兼容 API 配置检查接口
def get_ai_config() -> dict:  # 定义读取 AI 配置状态的函数
    api_key = get_config_value(*AI_API_KEY_NAMES)  # 读取兼容 API Key

    base_url = get_config_value(*AI_BASE_URL_NAMES)  # 读取兼容 API Base URL

    model = get_config_value(*AI_MODEL_NAMES)  # 读取兼容模型名称

    return {  # 返回配置状态字典
        "api_key_configured": bool(api_key),  # 返回是否已经配置 API Key
        "api_key_preview": mask_secret(api_key),  # 返回脱敏后的 API Key 预览
        "base_url": base_url,  # 返回当前配置的 Base URL
        "model": model,  # 返回当前配置的模型名称
        "ready": bool(api_key and model),  # 返回是否具备最小 AI 调用配置
    }  # 配置状态返回结束


@router.post("/api/jobs/{job_id}/ai-evaluate")  # 定义单个岗位 AI 评估接口
def evaluate_job_with_ai(job_id: int) -> dict:  # 定义接口函数，接收岗位 ID
    api_key = get_config_value(*AI_API_KEY_NAMES)  # 读取 DeepSeek API Key

    base_url = get_config_value(*AI_BASE_URL_NAMES)  # 读取 DeepSeek Base URL

    model = get_config_value(*AI_MODEL_NAMES)  # 读取 DeepSeek 模型名称

    if not api_key:  # 判断 API Key 是否缺失
        raise HTTPException(status_code=400, detail="AI_API_KEY 未配置")  # 返回配置缺失错误

    if not base_url:  # 判断 Base URL 是否缺失
        raise HTTPException(status_code=400, detail="AI_BASE_URL 未配置")  # 返回配置缺失错误

    if not model:  # 判断模型名称是否缺失
        raise HTTPException(status_code=400, detail="AI_MODEL 未配置")  # 返回配置缺失错误

    conn = get_db_connection()  # 获取 SQLite 数据库连接

    try:  # 开始数据库和 AI 调用流程
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))  # 根据岗位 ID 查询岗位

        row = cursor.fetchone()  # 读取查询结果

        if row is None:  # 判断岗位是否不存在
            raise HTTPException(status_code=404, detail=f"岗位不存在: {job_id}")  # 返回 404 错误

        job = row_to_dict(row)  # 把 SQLite 行对象转换成普通字典

        prompt = build_job_ai_prompt(job)  # 构建发送给 DeepSeek 的岗位提示词

        client = OpenAI(api_key=api_key, base_url=base_url)  # 创建 OpenAI-compatible 客户端

        try:  # 开始调用 DeepSeek API
            completion = client.chat.completions.create(  # 发起聊天补全请求
                model=model,  # 指定 DeepSeek 模型
                messages=[  # 构造消息列表
                    {"role": "system", "content": "你只输出合法 JSON，不输出 Markdown。"},  # 设置系统指令
                    {"role": "user", "content": prompt},  # 发送岗位评估提示词
                ],  # 消息列表结束
                temperature=0.2,  # 降低随机性，让 JSON 输出更稳定
            )  # DeepSeek 请求结束

        except Exception as exc:  # 捕获 DeepSeek 调用异常
            raise HTTPException(status_code=502, detail=f"AI 调用失败: {exc}")  # 返回 AI 网关错误

        raw_content = completion.choices[0].message.content or ""  # 取出 AI 返回的原始文本

        cleaned_content = clean_ai_json_text(raw_content)  # 清理 AI 返回文本里的 Markdown 代码块

        try:  # 开始解析 AI 返回 JSON
            ai_result = json.loads(cleaned_content)  # 把 JSON 文本解析成 Python 字典

        except json.JSONDecodeError:  # 捕获 JSON 解析失败
            raise HTTPException(status_code=502, detail=f"AI 返回内容不是合法 JSON: {raw_content}")  # 返回解析错误

        score = int(ai_result.get("score", 0))  # 读取并转换 AI 评分

        summary = str(ai_result.get("summary", ""))  # 读取 AI 总结

        risks = ai_result.get("risks", [])  # 读取 AI 风险点数组

        suggestions = ai_result.get("suggestions", [])  # 读取 AI 建议数组

        cursor.execute(  # 插入 AI 评估结果
            """
            INSERT INTO job_ai_evaluations (
                job_id,
                evaluation_type,
                model,
                score,
                summary,
                risks,
                suggestions,
                raw_response
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,  # 定义插入 AI 评估结果的 SQL
            (  # 开始准备 SQL 参数
                job_id,  # 写入岗位 ID
                "jd_basic",  # 写入评估类型
                model,  # 写入模型名称
                score,  # 写入 AI 评分
                summary,  # 写入 AI 总结
                json.dumps(risks, ensure_ascii=False),  # 写入风险点 JSON 字符串
                json.dumps(suggestions, ensure_ascii=False),  # 写入建议 JSON 字符串
                json.dumps(ai_result, ensure_ascii=False),  # 写入完整 AI 原始结构化结果
            ),  # SQL 参数结束
        )  # 插入 SQL 执行结束

        evaluation_id = cursor.lastrowid  # 获取刚插入的 AI 评估记录 ID

        conn.commit()  # 提交数据库修改

        return {  # 返回接口响应
            "id": evaluation_id,  # 返回 AI 评估记录 ID
            "job_id": job_id,  # 返回岗位 ID
            "evaluation_type": "jd_basic",  # 返回评估类型
            "model": model,  # 返回模型名称
            "score": score,  # 返回 AI 评分
            "summary": summary,  # 返回 AI 总结
            "risks": risks,  # 返回风险点数组
            "suggestions": suggestions,  # 返回建议数组
        }  # 接口响应结束

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接


@router.post("/api/jobs/{job_id}/resume-match")  # 定义简历和岗位 JD 的 AI 匹配接口
def match_active_resume_with_job(job_id: int) -> dict:  # 定义接口函数，接收岗位 ID
    api_key = get_config_value(*AI_API_KEY_NAMES)  # 读取 DeepSeek API Key

    base_url = get_config_value(*AI_BASE_URL_NAMES)  # 读取 DeepSeek Base URL

    model = get_config_value(*AI_MODEL_NAMES)  # 读取 DeepSeek 模型名称

    if not api_key:  # 判断 API Key 是否缺失
        raise HTTPException(status_code=400, detail="AI_API_KEY 未配置")  # 返回配置缺失错误

    if not base_url:  # 判断 Base URL 是否缺失
        raise HTTPException(status_code=400, detail="AI_BASE_URL 未配置")  # 返回配置缺失错误

    if not model:  # 判断模型名称是否缺失
        raise HTTPException(status_code=400, detail="AI_MODEL 未配置")  # 返回配置缺失错误

    conn = get_db_connection()  # 获取 SQLite 数据库连接

    try:  # 开始数据库查询、AI 调用和写入流程
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))  # 按岗位 ID 查询岗位

        job_row = cursor.fetchone()  # 读取岗位查询结果

        if job_row is None:  # 判断岗位是否不存在
            raise HTTPException(status_code=404, detail=f"岗位不存在: {job_id}")  # 返回岗位不存在错误

        cursor.execute("SELECT * FROM resumes WHERE status = 'active' ORDER BY id DESC LIMIT 1")  # 查询当前启用简历

        resume_row = cursor.fetchone()  # 读取当前启用简历

        if resume_row is None:  # 判断是否没有启用简历
            raise HTTPException(status_code=400, detail="当前没有启用简历")  # 返回没有启用简历错误

        job = row_to_dict(job_row)  # 把岗位行对象转换成普通字典

        resume = row_to_dict(resume_row)  # 把简历行对象转换成普通字典

        prompt = build_resume_match_prompt(resume, job)  # 构建简历和岗位匹配提示词

        client = OpenAI(api_key=api_key, base_url=base_url)  # 创建 OpenAI-compatible 客户端

        try:  # 开始调用 DeepSeek API
            completion = client.chat.completions.create(  # 发起聊天补全请求
                model=model,  # 指定 DeepSeek 模型
                messages=[  # 构造消息列表
                    {"role": "system", "content": "你只输出合法 JSON，不输出 Markdown。"},  # 设置系统指令
                    {"role": "user", "content": prompt},  # 发送简历和岗位匹配提示词
                ],  # 消息列表结束
                temperature=0.2,  # 降低随机性，让 JSON 输出更稳定
            )  # DeepSeek 请求结束

        except Exception as exc:  # 捕获 DeepSeek 调用异常
            raise HTTPException(status_code=502, detail=f"AI 调用失败: {exc}")  # 返回 AI 调用失败错误

        raw_content = completion.choices[0].message.content or ""  # 取出 AI 返回的原始文本

        cleaned_content = clean_ai_json_text(raw_content)  # 清理 AI 返回文本里的 Markdown 代码块

        try:  # 开始解析 AI 返回 JSON
            match_result = json.loads(cleaned_content)  # 把 JSON 文本解析成 Python 字典

        except json.JSONDecodeError:  # 捕获 JSON 解析失败
            raise HTTPException(status_code=502, detail=f"AI 返回内容不是合法 JSON: {raw_content}")  # 返回解析错误

        score = int(match_result.get("score", 0))  # 读取并转换匹配分数

        score = max(0, min(score, 100))  # 把匹配分数限制在 0 到 100 之间

        grade = str(match_result.get("grade", ""))  # 读取匹配评级

        match_summary = str(match_result.get("match_summary", ""))  # 读取匹配总结

        strengths = match_result.get("strengths", [])  # 读取匹配优势列表

        risks = match_result.get("risks", [])  # 读取匹配风险列表

        rewrite_suggestions = match_result.get("rewrite_suggestions", [])  # 读取简历改写建议列表

        if not isinstance(strengths, list):  # 判断 strengths 是否不是数组
            strengths = [str(strengths)]  # 把非数组 strengths 转成单元素数组

        if not isinstance(risks, list):  # 判断 risks 是否不是数组
            risks = [str(risks)]  # 把非数组 risks 转成单元素数组

        if not isinstance(rewrite_suggestions, list):  # 判断 rewrite_suggestions 是否不是数组
            rewrite_suggestions = [str(rewrite_suggestions)]  # 把非数组 rewrite_suggestions 转成单元素数组

        cursor.execute(  # 插入简历岗位匹配结果
            """
            INSERT INTO resume_job_matches (
                resume_id,
                job_id,
                model,
                score,
                grade,
                match_summary,
                strengths,
                risks,
                rewrite_suggestions,
                raw_response
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,  # 定义插入匹配结果的 SQL
            (  # 开始准备 SQL 参数
                resume["id"],  # 写入简历 ID
                job_id,  # 写入岗位 ID
                model,  # 写入模型名称
                score,  # 写入匹配分数
                grade,  # 写入匹配评级
                match_summary,  # 写入匹配总结
                json.dumps(strengths, ensure_ascii=False),  # 写入匹配优势 JSON 字符串
                json.dumps(risks, ensure_ascii=False),  # 写入匹配风险 JSON 字符串
                json.dumps(rewrite_suggestions, ensure_ascii=False),  # 写入改写建议 JSON 字符串
                json.dumps(match_result, ensure_ascii=False),  # 写入完整 AI 原始结构化结果
            ),  # SQL 参数结束
        )  # 插入 SQL 执行结束

        match_id = cursor.lastrowid  # 获取刚插入的匹配记录 ID

        conn.commit()  # 提交数据库修改

        return {  # 返回接口响应
            "id": match_id,  # 返回匹配记录 ID
            "resume_id": resume["id"],  # 返回简历 ID
            "resume_name": resume["name"],  # 返回简历名称
            "job_id": job_id,  # 返回岗位 ID
            "model": model,  # 返回模型名称
            "score": score,  # 返回匹配分数
            "grade": grade,  # 返回匹配评级
            "match_summary": match_summary,  # 返回匹配总结
            "strengths": strengths,  # 返回匹配优势列表
            "risks": risks,  # 返回匹配风险列表
            "rewrite_suggestions": rewrite_suggestions,  # 返回简历改写建议列表
        }  # 接口响应结束

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接


@router.get("/api/jobs/{job_id}/resume-matches")  # 定义查看某个岗位简历匹配历史的接口
def list_job_resume_matches(job_id: int) -> dict:  # 定义接口函数，接收岗位 ID
    conn = get_db_connection()  # 获取 SQLite 数据库连接

    try:  # 开始数据库查询流程
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute("SELECT id FROM jobs WHERE id = ?", (job_id,))  # 先检查岗位是否存在

        job_row = cursor.fetchone()  # 读取岗位查询结果

        if job_row is None:  # 判断岗位是否不存在
            raise HTTPException(status_code=404, detail=f"岗位不存在: {job_id}")  # 返回岗位不存在错误

        cursor.execute(  # 查询当前岗位的简历匹配历史
            """
            SELECT
                resume_job_matches.id,
                resume_job_matches.resume_id,
                resumes.name AS resume_name,
                resume_job_matches.job_id,
                resume_job_matches.model,
                resume_job_matches.score,
                resume_job_matches.grade,
                resume_job_matches.match_summary,
                resume_job_matches.strengths,
                resume_job_matches.risks,
                resume_job_matches.rewrite_suggestions,
                resume_job_matches.created_at
            FROM resume_job_matches
            LEFT JOIN resumes
            ON resumes.id = resume_job_matches.resume_id
            WHERE resume_job_matches.job_id = ?
            ORDER BY resume_job_matches.id DESC
            """,  # 按匹配记录 ID 倒序返回，最新匹配排在最前面
            (job_id,),  # 传入岗位 ID 作为查询参数
        )  # 简历匹配历史查询结束

        rows = cursor.fetchall()  # 读取全部匹配历史记录

        items = []  # 创建列表，用来保存处理后的匹配记录

        for row in rows:  # 遍历每一条匹配记录
            item = row_to_dict(row)  # 把 SQLite 行对象转换成普通字典

            try:  # 尝试解析 strengths 字段
                item["strengths"] = json.loads(item["strengths"] or "[]")  # 把 strengths 的 JSON 字符串转回数组

            except json.JSONDecodeError:  # 如果 strengths 不是合法 JSON
                item["strengths"] = []  # 返回空数组，避免接口报错

            try:  # 尝试解析 risks 字段
                item["risks"] = json.loads(item["risks"] or "[]")  # 把 risks 的 JSON 字符串转回数组

            except json.JSONDecodeError:  # 如果 risks 不是合法 JSON
                item["risks"] = []  # 返回空数组，避免接口报错

            try:  # 尝试解析 rewrite_suggestions 字段
                item["rewrite_suggestions"] = json.loads(item["rewrite_suggestions"] or "[]")  # 把 rewrite_suggestions 的 JSON 字符串转回数组

            except json.JSONDecodeError:  # 如果 rewrite_suggestions 不是合法 JSON
                item["rewrite_suggestions"] = []  # 返回空数组，避免接口报错

            items.append(item)  # 把处理后的匹配记录加入返回列表

        return {  # 返回接口响应
            "job_id": job_id,  # 返回岗位 ID
            "count": len(items),  # 返回匹配记录数量
            "items": items,  # 返回匹配记录列表
        }  # 接口响应结束

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接


@router.get("/api/jobs/{job_id}/ai-evaluations")  # 定义查看某个岗位 AI 评估历史的接口
def list_job_ai_evaluations(job_id: int) -> dict:  # 定义接口函数，接收岗位 ID
    conn = get_db_connection()  # 获取 SQLite 数据库连接

    try:  # 开始数据库查询流程
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute("SELECT id FROM jobs WHERE id = ?", (job_id,))  # 先检查岗位是否存在

        job_row = cursor.fetchone()  # 读取岗位查询结果

        if job_row is None:  # 判断岗位是否不存在
            raise HTTPException(status_code=404, detail=f"岗位不存在: {job_id}")  # 返回岗位不存在错误

        cursor.execute(  # 查询当前岗位的 AI 评估历史
            """
            SELECT
                id,
                job_id,
                evaluation_type,
                model,
                score,
                summary,
                risks,
                suggestions,
                created_at
            FROM job_ai_evaluations
            WHERE job_id = ?
            ORDER BY id DESC
            """,  # 按 ID 倒序返回，最新评估排在最前面
            (job_id,),  # 传入岗位 ID 作为查询参数
        )  # AI 评估历史查询结束

        rows = cursor.fetchall()  # 读取全部 AI 评估记录

        items = []  # 创建列表，用来保存处理后的评估记录

        for row in rows:  # 遍历每一条 AI 评估记录
            item = row_to_dict(row)  # 把 SQLite 行对象转换成普通字典

            try:  # 尝试解析 risks 字段
                item["risks"] = json.loads(item["risks"] or "[]")  # 把 risks 的 JSON 字符串转回数组

            except json.JSONDecodeError:  # 如果 risks 不是合法 JSON
                item["risks"] = []  # 返回空数组，避免接口报错

            try:  # 尝试解析 suggestions 字段
                item["suggestions"] = json.loads(item["suggestions"] or "[]")  # 把 suggestions 的 JSON 字符串转回数组

            except json.JSONDecodeError:  # 如果 suggestions 不是合法 JSON
                item["suggestions"] = []  # 返回空数组，避免接口报错

            items.append(item)  # 把处理后的评估记录加入返回列表

        return {  # 返回接口响应
            "job_id": job_id,  # 返回岗位 ID
            "count": len(items),  # 返回评估记录数量
            "items": items,  # 返回评估记录列表
        }  # 接口响应结束

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接

@router.post("/api/resumes/{resume_id}/ai-polish-section")  # 注册简历段落润色接口
def polish_resume_section_with_ai(  # 定义润色接口函数
    resume_id: int,  # 接收简历 ID
    payload: ResumeSectionPolishRequest,  # 接收润色请求体
) -> dict:
    selected_text = payload.selected_text.strip()  # 清理选中文字首尾空白

    if not selected_text:  # 判断选中文字是否为空
        raise HTTPException(
            status_code=400,
            detail="选中内容不能为空",
        )

    conn = get_db_connection()  # 获取数据库连接

    try:  # 开始查询简历和岗位
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute(  # 查询目标简历
            "SELECT * FROM resumes WHERE id = ?",
            (resume_id,),
        )

        resume_row = cursor.fetchone()  # 读取简历记录

        if resume_row is None:  # 判断简历是否不存在
            raise HTTPException(  # 返回明确的 404 错误
                status_code=404,
                detail=f"简历不存在: {resume_id}",
            )

        resume = row_to_dict(resume_row)  # 将简历记录转换成字典

        if resume.get("resume_type") != "job_custom":  # 判断是否为岗位定制简历
            raise HTTPException(  # 非岗位定制简历不能使用该接口
                status_code=400,
                detail="只有岗位定制简历可以使用该接口",
            )

        cursor.execute(  # 查询简历关联的目标岗位
            "SELECT * FROM jobs WHERE id = ?",
            (resume["target_job_id"],),
        )

        job_row = cursor.fetchone()  # 读取岗位记录

        if job_row is None:  # 判断目标岗位是否不存在
            raise HTTPException(
                status_code=404,
                detail=f"岗位不存在: {resume['target_job_id']}",
            )

        job = row_to_dict(job_row)  # 将岗位记录转换成字典

        try:
            return polish_resume_section(
                selected_text=selected_text,
                resume_content=resume["content"],
                job=job,
                action=payload.action,
            )

        except AIServiceConfigurationError as exc:
            raise HTTPException(
                status_code=400,
                detail=str(exc),
            ) from exc

        except (AIServiceCallError, AIServiceResponseError) as exc:
            raise HTTPException(
                status_code=502,
                detail=str(exc),
            ) from exc

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接      

