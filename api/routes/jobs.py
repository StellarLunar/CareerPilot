# 岗位列表、岗位详情、人工筛选、投递状态
from datetime import datetime  # 导入 datetime，用来记录首次投递时间

from typing import Optional  # 导入 Optional，用来表示可选查询参数

from fastapi import APIRouter, HTTPException, Query  # 导入路由、异常和查询参数工具

from api.db import get_db_connection, row_to_dict  # 导入数据库连接函数和行转换函数

from api.schemas import ApplicationStatusRequest, BossAssistApplyRequest, ReviewStatusRequest  # 导入岗位状态更新请求体

from api.services.apply_assist_service import (  # 导入半自动投递辅助服务函数
    ApplyAssistAutomationError,
    ApplyAssistBlockedError,
    generate_greeting,
    insert_apply_assist,
    try_fill_boss_greeting,
    update_apply_assist_status,
)


router = APIRouter(prefix="/api/jobs", tags=["jobs"])  # 创建岗位接口路由器，并统一添加 /api/jobs 前缀


REVIEW_STATUSES = {"pending", "liked", "ignored"}  # 定义允许的人工筛选状态集合


APPLICATION_STATUSES = {"not_applied", "applied", "interviewing", "rejected", "offered"}  # 定义允许的投递状态集合


@router.get("")  # 定义岗位列表接口，对应 GET /api/jobs
def list_jobs(  # 定义读取岗位列表函数
    status: Optional[str] = Query(default=None),  # 接收可选状态参数，用来按 filter_status 过滤
    limit: int = Query(default=50, ge=1, le=500),  # 接收返回数量限制，最少 1 条，最多 500 条
) -> dict:  # 声明接口返回字典
    conn = get_db_connection()  # 获取 SQLite 数据库连接

    try:  # 开始数据库查询流程
        cursor = conn.cursor()  # 创建数据库游标

        if status:  # 判断是否传入了 filter_status 过滤条件
            cursor.execute(  # 执行带状态过滤的岗位列表查询
                "SELECT jobs.*, "  # 查询 jobs 表的全部字段
                "latest_eval.score AS latest_ai_score, "  # 查询最新 AI 评估分数
                "latest_eval.summary AS latest_ai_summary, "  # 查询最新 AI 评估总结
                "latest_eval.model AS latest_ai_model, "  # 查询最新 AI 评估使用的模型
                "latest_eval.created_at AS latest_ai_created_at "  # 查询最新 AI 评估创建时间
                "FROM jobs "  # 从 jobs 表开始查询
                "LEFT JOIN job_ai_evaluations AS latest_eval "  # 左连接 AI 评估表
                "ON latest_eval.id = ( "  # 使用子查询匹配最新 AI 评估记录
                "SELECT id "  # 子查询只返回评估记录 ID
                "FROM job_ai_evaluations "  # 子查询来源于 AI 评估表
                "WHERE job_id = jobs.id "  # 只查询当前岗位对应的 AI 评估
                "ORDER BY id DESC "  # 按评估记录 ID 倒序排列
                "LIMIT 1 "  # 只取最新一条评估记录
                ") "  # 结束最新 AI 评估子查询
                "WHERE jobs.filter_status = ? "  # 按岗位过滤状态筛选
                "ORDER BY jobs.id DESC "  # 岗位按 ID 倒序返回
                "LIMIT ?",  # 限制返回数量
                (status, limit),  # 传入过滤状态和返回数量
            )  # SQL 执行结束

        else:  # 如果没有传入状态过滤条件
            cursor.execute(  # 执行默认岗位列表查询
                "SELECT jobs.*, "  # 查询 jobs 表的全部字段
                "latest_eval.score AS latest_ai_score, "  # 查询最新 AI 评估分数
                "latest_eval.summary AS latest_ai_summary, "  # 查询最新 AI 评估总结
                "latest_eval.model AS latest_ai_model, "  # 查询最新 AI 评估使用的模型
                "latest_eval.created_at AS latest_ai_created_at "  # 查询最新 AI 评估创建时间
                "FROM jobs "  # 从 jobs 表开始查询
                "LEFT JOIN job_ai_evaluations AS latest_eval "  # 左连接 AI 评估表
                "ON latest_eval.id = ( "  # 使用子查询匹配最新 AI 评估记录
                "SELECT id "  # 子查询只返回评估记录 ID
                "FROM job_ai_evaluations "  # 子查询来源于 AI 评估表
                "WHERE job_id = jobs.id "  # 只查询当前岗位对应的 AI 评估
                "ORDER BY id DESC "  # 按评估记录 ID 倒序排列
                "LIMIT 1 "  # 只取最新一条评估记录
                ") "  # 结束最新 AI 评估子查询
                "ORDER BY jobs.id DESC "  # 岗位按 ID 倒序返回
                "LIMIT ?",  # 限制返回数量
                (limit,),  # 传入返回数量
            )  # SQL 执行结束

        rows = cursor.fetchall()  # 读取全部查询结果

        jobs = [row_to_dict(row) for row in rows]  # 把每一行 SQLite 结果转换成普通字典

        return {"items": jobs, "count": len(jobs)}  # 返回岗位列表和数量

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接


@router.get("/{job_id}")  # 定义单个岗位详情接口，对应 GET /api/jobs/{job_id}
def get_job(job_id: int) -> dict:  # 定义读取单个岗位函数
    conn = get_db_connection()  # 获取 SQLite 数据库连接

    try:  # 开始数据库查询流程
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))  # 按岗位 ID 查询岗位

        row = cursor.fetchone()  # 读取一条查询结果

        if row is None:  # 判断岗位是否不存在
            raise HTTPException(status_code=404, detail=f"岗位不存在: {job_id}")  # 返回 404 错误

        return row_to_dict(row)  # 返回岗位详情字典

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接


@router.post("/{job_id}/review-status")  # 定义修改人工筛选状态接口
def update_review_status(job_id: int, payload: ReviewStatusRequest) -> dict:  # 定义修改人工筛选状态函数
    if payload.status not in REVIEW_STATUSES:  # 判断传入状态是否合法
        raise HTTPException(status_code=400, detail=f"不支持的人工筛选状态: {payload.status}")  # 返回 400 错误

    conn = get_db_connection()  # 获取 SQLite 数据库连接

    try:  # 开始数据库修改流程
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute("SELECT id FROM jobs WHERE id = ?", (job_id,))  # 查询岗位是否存在

        row = cursor.fetchone()  # 读取岗位查询结果

        if row is None:  # 判断岗位是否不存在
            raise HTTPException(status_code=404, detail=f"岗位不存在: {job_id}")  # 返回 404 错误

        cursor.execute(  # 执行人工筛选状态更新
            "UPDATE jobs SET review_status = ? WHERE id = ?",  # 更新 review_status 字段
            (payload.status, job_id),  # 传入新状态和岗位 ID
        )  # 更新 SQL 执行结束

        conn.commit()  # 提交数据库修改

        cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))  # 重新查询更新后的岗位

        updated_row = cursor.fetchone()  # 读取更新后的岗位

        return row_to_dict(updated_row)  # 返回更新后的岗位详情

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接


@router.post("/{job_id}/application-status")  # 定义修改投递状态接口
def update_application_status(job_id: int, payload: ApplicationStatusRequest) -> dict:  # 定义修改投递状态函数
    if payload.status not in APPLICATION_STATUSES:  # 判断传入状态是否合法
        raise HTTPException(status_code=400, detail=f"不支持的投递状态: {payload.status}")  # 返回 400 错误

    conn = get_db_connection()  # 获取 SQLite 数据库连接

    try:  # 开始数据库修改流程
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute("SELECT applied_at FROM jobs WHERE id = ?", (job_id,))  # 查询岗位当前首次投递时间

        row = cursor.fetchone()  # 读取岗位查询结果

        if row is None:  # 判断岗位是否不存在
            raise HTTPException(status_code=404, detail=f"岗位不存在: {job_id}")  # 返回 404 错误

        current_applied_at = row["applied_at"]  # 读取当前首次投递时间

        next_applied_at = current_applied_at  # 默认保持首次投递时间不变

        if payload.status == "applied" and not current_applied_at:  # 判断是否首次标记为已投递
            next_applied_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # 生成当前时间字符串

        if payload.notes is None:  # 判断这次是否没有传备注
            cursor.execute(  # 执行不更新备注的 SQL
                "UPDATE jobs "  # 指定更新 jobs 表
                "SET application_status = ?, applied_at = ? "  # 更新投递状态和首次投递时间
                "WHERE id = ?",  # 按岗位 ID 更新
                (payload.status, next_applied_at, job_id),  # 传入投递状态、投递时间和岗位 ID
            )  # 更新 SQL 执行结束

        else:  # 如果这次传了备注
            cursor.execute(  # 执行更新备注的 SQL
                "UPDATE jobs "  # 指定更新 jobs 表
                "SET application_status = ?, applied_at = ?, notes = ? "  # 更新投递状态、首次投递时间和备注
                "WHERE id = ?",  # 按岗位 ID 更新
                (payload.status, next_applied_at, payload.notes, job_id),  # 传入投递状态、投递时间、备注和岗位 ID
            )  # 更新 SQL 执行结束

        conn.commit()  # 提交数据库修改

        cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))  # 重新查询更新后的岗位

        updated_row = cursor.fetchone()  # 读取更新后的岗位

        return row_to_dict(updated_row)  # 返回更新后的岗位详情

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接


@router.post("/{job_id}/greeting")  # 定义生成 BOSS 打招呼语接口
def generate_job_greeting(job_id: int) -> dict:  # 根据岗位和简历生成打招呼语并写入辅助记录
    conn = get_db_connection()  # 获取 SQLite 数据库连接

    try:  # 开始数据库和 AI 调用流程
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))  # 查询目标岗位
        job_row = cursor.fetchone()  # 读取岗位记录

        if job_row is None:  # 判断岗位是否存在
            raise HTTPException(status_code=404, detail=f"岗位不存在: {job_id}")  # 返回岗位不存在

        cursor.execute(  # 优先查询该岗位对应的岗位定制简历
            "SELECT * FROM resumes "
            "WHERE target_job_id = ? "
            "AND resume_type = 'job_custom' "
            "ORDER BY id DESC "
            "LIMIT 1",
            (job_id,),
        )
        resume_row = cursor.fetchone()  # 读取岗位定制简历

        if resume_row is None:  # 如果没有岗位定制简历
            cursor.execute("SELECT * FROM resumes WHERE status = 'active' ORDER BY id DESC LIMIT 1")  # 回退到当前启用简历
            resume_row = cursor.fetchone()  # 读取当前启用简历

        if resume_row is None:  # 如果没有任何可用简历
            raise HTTPException(status_code=400, detail="当前没有可用于生成打招呼语的简历")  # 返回可读错误

        job = row_to_dict(job_row)  # 转换岗位记录
        resume = row_to_dict(resume_row)  # 转换简历记录

        try:  # 开始调用 AI 生成打招呼语
            generated = generate_greeting(job, resume)  # 获取打招呼语和模型名称
        except ValueError as exc:  # 捕获配置或响应错误
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:  # 捕获 AI 调用异常
            raise HTTPException(status_code=502, detail=f"AI 打招呼语生成失败: {exc}") from exc

        assist = insert_apply_assist(  # 写入辅助投递记录
            cursor=cursor,
            job_id=job_id,
            resume_id=resume["id"],
            greeting_text=generated["greeting_text"],
            model=generated["model"],
        )
        conn.commit()  # 提交数据库写入

        return assist  # 返回新建辅助记录

    finally:  # 无论成功失败都关闭连接
        conn.close()


@router.post("/{job_id}/boss-assist-apply")  # 定义 BOSS 半自动投递辅助接口
def boss_assist_apply(job_id: int, payload: BossAssistApplyRequest) -> dict:  # 根据辅助记录准备打开 BOSS 半自动投递
    conn = get_db_connection()  # 获取 SQLite 数据库连接

    try:  # 开始查询辅助记录
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))  # 查询岗位是否存在
        job_row = cursor.fetchone()  # 读取岗位记录

        if job_row is None:  # 判断岗位是否存在
            raise HTTPException(status_code=404, detail=f"岗位不存在: {job_id}")  # 返回岗位不存在

        cursor.execute(  # 查询辅助投递记录是否属于当前岗位
            "SELECT * FROM job_apply_assists WHERE id = ? AND job_id = ?",
            (payload.assist_id, job_id),
        )
        assist_row = cursor.fetchone()  # 读取辅助记录

        if assist_row is None:  # 判断辅助记录是否存在
            raise HTTPException(status_code=404, detail=f"辅助投递记录不存在: {payload.assist_id}")  # 返回辅助记录不存在

        job = row_to_dict(job_row)  # 转换岗位记录，供自动化读取 job_url
        assist = row_to_dict(assist_row)  # 转换辅助记录，供自动化读取打招呼语

        update_apply_assist_status(  # 先记录已经开始打开 BOSS 页面
            cursor=cursor,
            assist_id=payload.assist_id,
            status="opened",
        )
        conn.commit()  # 提交 opened 状态，方便中途失败时也有痕迹

        try:  # 开始执行 BOSS 半自动填入
            result = try_fill_boss_greeting(job.get("job_url") or "", assist["greeting_text"])  # 调用 DrissionPage 自动化
            updated = update_apply_assist_status(  # 根据自动化结果写回状态
                cursor=cursor,
                assist_id=payload.assist_id,
                status=result["status"],
                error_message=None if result["status"] == "filled" else result["message"],
            )
            conn.commit()  # 提交最终状态
            return {  # 返回前端可展示的执行结果
                "assist_id": payload.assist_id,
                "job_id": job_id,
                "assist_status": updated["assist_status"],
                "message": result["message"],
            }
        except ApplyAssistBlockedError as exc:  # 登录、验证、空链接等安全阻断
            updated = update_apply_assist_status(
                cursor=cursor,
                assist_id=payload.assist_id,
                status="blocked",
                error_message=str(exc),
            )
            conn.commit()
            return {
                "assist_id": payload.assist_id,
                "job_id": job_id,
                "assist_status": updated["assist_status"],
                "message": str(exc),
            }
        except ApplyAssistAutomationError as exc:  # 自动化过程异常
            updated = update_apply_assist_status(
                cursor=cursor,
                assist_id=payload.assist_id,
                status="failed",
                error_message=str(exc),
            )
            conn.commit()
            return {
                "assist_id": payload.assist_id,
                "job_id": job_id,
                "assist_status": updated["assist_status"],
                "message": str(exc),
            }

    finally:  # 无论成功失败都关闭连接
        conn.close()
