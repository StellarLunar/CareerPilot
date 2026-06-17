# 岗位列表、岗位详情、人工筛选、投递状态
from datetime import datetime  # 导入 datetime，用来记录首次投递时间

from typing import Optional  # 导入 Optional，用来表示可选查询参数

from fastapi import APIRouter, HTTPException, Query  # 导入路由、异常和查询参数工具

from api.db import get_db_connection, row_to_dict  # 导入数据库连接函数和行转换函数

from api.schemas import ApplicationStatusRequest, ReviewStatusRequest  # 导入岗位状态更新请求体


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