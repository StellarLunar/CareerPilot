# 简历接口

from typing import Optional  # 导入 Optional，用来表示可选查询参数

from fastapi import APIRouter, HTTPException, Query  # 导入路由器、接口异常和查询参数工具

from api.db import get_db_connection, row_to_dict  # 导入数据库连接函数和行转换函数

from api.schemas import ResumeCreateRequest, ResumeUpdateRequest  # 导入创建简历和更新简历请求体


router = APIRouter(prefix="/api/resumes", tags=["resumes"])  # 创建简历库路由器，并统一添加 /api/resumes 前缀


RESUME_FORMATS = {"markdown"}  # 定义第一版允许的简历内容格式集合


RESUME_SOURCES = {"manual", "imported", "ai_generated"}  # 定义第一版允许的简历来源集合


@router.get("")  # 定义简历列表接口，对应 GET /api/resumes
def list_resumes(status: Optional[str] = Query(default=None)) -> dict:  # 定义读取简历列表函数，支持按状态过滤
    conn = get_db_connection()  # 获取 SQLite 数据库连接

    try:  # 开始数据库查询流程
        cursor = conn.cursor()  # 创建数据库游标

        if status:  # 判断是否传入状态过滤条件
            cursor.execute(  # 执行带状态过滤的简历查询
                "SELECT * FROM resumes WHERE status = ? ORDER BY id DESC",  # 查询指定状态的简历并按 ID 倒序返回
                (status,),  # 传入状态参数
            )  # SQL 执行结束

        else:  # 如果没有传入状态过滤条件
            cursor.execute("SELECT * FROM resumes ORDER BY id DESC")  # 查询全部简历并按 ID 倒序返回

        rows = cursor.fetchall()  # 读取全部查询结果

        resumes = [row_to_dict(row) for row in rows]  # 把每一行 SQLite 结果转换成普通字典

        return {"items": resumes, "count": len(resumes)}  # 返回简历列表和数量

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接


@router.post("")  # 定义创建简历接口，对应 POST /api/resumes
def create_resume(payload: ResumeCreateRequest) -> dict:  # 定义创建简历函数，接收请求体
    name = payload.name.strip()  # 清理简历名称首尾空白

    content = payload.content.strip()  # 清理简历正文首尾空白

    content_format = payload.content_format.strip()  # 清理内容格式首尾空白

    source = payload.source.strip()  # 清理简历来源首尾空白

    if not name:  # 判断简历名称是否为空
        raise HTTPException(status_code=400, detail="简历名称不能为空")  # 返回参数错误

    if not content:  # 判断简历正文是否为空
        raise HTTPException(status_code=400, detail="简历内容不能为空")  # 返回参数错误

    if content_format not in RESUME_FORMATS:  # 判断简历内容格式是否合法
        raise HTTPException(status_code=400, detail=f"不支持的简历格式: {content_format}")  # 返回格式错误

    if source not in RESUME_SOURCES:  # 判断简历来源是否合法
        raise HTTPException(status_code=400, detail=f"不支持的简历来源: {source}")  # 返回来源错误

    conn = get_db_connection()  # 获取 SQLite 数据库连接

    try:  # 开始数据库写入流程
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute(  # 执行创建简历 SQL
            """
            INSERT INTO resumes (
                name,
                content,
                content_format,
                status,
                source,
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,  # 插入简历名称、正文、格式、状态、来源和备注
            (name, content, content_format, "inactive", source, payload.notes),  # 传入创建简历需要的参数
        )  # 插入 SQL 执行结束

        resume_id = cursor.lastrowid  # 获取刚创建的简历 ID

        conn.commit()  # 提交数据库修改

        cursor.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,))  # 查询刚创建的简历

        row = cursor.fetchone()  # 读取刚创建的简历记录

        return row_to_dict(row)  # 返回刚创建的简历

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接


@router.get("/active/current")  # 定义获取当前启用简历接口，对应 GET /api/resumes/active/current
def get_active_resume() -> dict:  # 定义读取当前启用简历函数
    conn = get_db_connection()  # 获取 SQLite 数据库连接

    try:  # 开始数据库查询流程
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute("SELECT * FROM resumes WHERE status = 'active' ORDER BY id DESC LIMIT 1")  # 查询当前启用简历

        row = cursor.fetchone()  # 读取一条查询结果

        if row is None:  # 判断是否没有启用简历
            raise HTTPException(status_code=404, detail="当前没有启用简历")  # 返回 404 错误

        return row_to_dict(row)  # 返回当前启用简历详情

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接


@router.get("/{resume_id}")  # 定义单份简历详情接口，对应 GET /api/resumes/{resume_id}
def get_resume(resume_id: int) -> dict:  # 定义读取单份简历函数，接收简历 ID
    conn = get_db_connection()  # 获取 SQLite 数据库连接

    try:  # 开始数据库查询流程
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,))  # 按简历 ID 查询简历

        row = cursor.fetchone()  # 读取一条查询结果

        if row is None:  # 判断简历是否不存在
            raise HTTPException(status_code=404, detail=f"简历不存在: {resume_id}")  # 返回 404 错误

        return row_to_dict(row)  # 返回简历详情

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接


@router.post("/{resume_id}")  # 定义更新简历接口，对应 POST /api/resumes/{resume_id}
def update_resume(resume_id: int, payload: ResumeUpdateRequest) -> dict:  # 定义更新简历函数，接收简历 ID 和请求体
    conn = get_db_connection()  # 获取 SQLite 数据库连接

    try:  # 开始数据库更新流程
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,))  # 查询目标简历是否存在

        row = cursor.fetchone()  # 读取目标简历查询结果

        if row is None:  # 判断目标简历是否不存在
            raise HTTPException(status_code=404, detail=f"简历不存在: {resume_id}")  # 返回 404 错误

        current = row_to_dict(row)  # 把当前简历记录转换成普通字典

        name = payload.name.strip() if payload.name is not None else current["name"]  # 计算新的简历名称

        content = payload.content.strip() if payload.content is not None else current["content"]  # 计算新的简历正文

        content_format = payload.content_format.strip() if payload.content_format is not None else current["content_format"]  # 计算新的内容格式

        source = payload.source.strip() if payload.source is not None else current["source"]  # 计算新的简历来源

        notes = payload.notes if payload.notes is not None else current["notes"]  # 计算新的备注内容

        if not name:  # 判断简历名称是否为空
            raise HTTPException(status_code=400, detail="简历名称不能为空")  # 返回参数错误

        if not content:  # 判断简历正文是否为空
            raise HTTPException(status_code=400, detail="简历内容不能为空")  # 返回参数错误

        if content_format not in RESUME_FORMATS:  # 判断简历内容格式是否合法
            raise HTTPException(status_code=400, detail=f"不支持的简历格式: {content_format}")  # 返回格式错误

        if source not in RESUME_SOURCES:  # 判断简历来源是否合法
            raise HTTPException(status_code=400, detail=f"不支持的简历来源: {source}")  # 返回来源错误

        cursor.execute(  # 执行更新简历 SQL
            """
            UPDATE resumes
            SET name = ?,
                content = ?,
                content_format = ?,
                source = ?,
                notes = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,  # 更新简历名称、正文、格式、来源、备注和更新时间
            (name, content, content_format, source, notes, resume_id),  # 传入更新参数
        )  # 更新 SQL 执行结束

        conn.commit()  # 提交数据库修改

        cursor.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,))  # 查询更新后的简历

        updated_row = cursor.fetchone()  # 读取更新后的简历记录

        return row_to_dict(updated_row)  # 返回更新后的简历

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接


@router.post("/{resume_id}/activate")  # 定义启用简历接口，对应 POST /api/resumes/{resume_id}/activate
def activate_resume(resume_id: int) -> dict:  # 定义启用简历函数，接收简历 ID
    conn = get_db_connection()  # 获取 SQLite 数据库连接

    try:  # 开始数据库修改流程
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute("SELECT id FROM resumes WHERE id = ?", (resume_id,))  # 查询目标简历是否存在

        row = cursor.fetchone()  # 读取目标简历查询结果

        if row is None:  # 判断目标简历是否不存在
            raise HTTPException(status_code=404, detail=f"简历不存在: {resume_id}")  # 返回 404 错误

        cursor.execute("UPDATE resumes SET status = 'inactive', updated_at = CURRENT_TIMESTAMP")  # 先停用所有简历

        cursor.execute(  # 再启用目标简历
            "UPDATE resumes SET status = 'active', updated_at = CURRENT_TIMESTAMP WHERE id = ?",  # 设置目标简历为 active
            (resume_id,),  # 传入目标简历 ID
        )  # 启用 SQL 执行结束

        conn.commit()  # 提交数据库修改

        cursor.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,))  # 查询启用后的目标简历

        updated_row = cursor.fetchone()  # 读取启用后的目标简历

        return row_to_dict(updated_row)  # 返回启用后的目标简历

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接