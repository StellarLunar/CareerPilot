#创建数据库
import sqlite3  # 导入 sqlite3，用来操作 SQLite 数据库
from pathlib import Path  # 导入 Path，用来处理数据库文件路径

#初始化数据库
def init_db(db_path: str) -> None:  # 定义函数：初始化 SQLite 数据库
    path = Path(db_path)  # 把传入的数据库路径转换成 Path 对象

    path.parent.mkdir(parents=True, exist_ok=True)  # 确保数据库所在的 data 目录存在

    conn = sqlite3.connect(path)  # 连接 SQLite 数据库，如果文件不存在会自动创建

    cursor = conn.cursor()  # 创建数据库游标，用来执行 SQL

    cursor.execute(  # 执行建表语句
        """
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            source_job_id TEXT NOT NULL,
            title TEXT NOT NULL,
            company TEXT,
            salary TEXT,
            city TEXT,
            experience TEXT,
            education TEXT,
            company_size TEXT,
            industry TEXT,
            description TEXT,
            job_url TEXT,
            filter_status TEXT DEFAULT 'pending',
            filter_reasons TEXT,
            review_status TEXT DEFAULT 'pending',
            application_status TEXT DEFAULT 'not_applied',  
            applied_at TEXT, 
            notes TEXT, 
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(source, source_job_id)
        )
        """
    )  # 建表语句结束

    conn.commit()  # 提交数据库变更

    conn.close()  # 关闭数据库连接

#保存单个岗位（插入）
def save_job(db_path: str, job: dict) -> bool:  # 定义函数：保存单个岗位，返回是否新插入
    conn = sqlite3.connect(db_path)  # 连接 SQLite 数据库

    cursor = conn.cursor()  # 创建数据库游标，用来执行 SQL

    cursor.execute(  # 执行插入语句，重复岗位会被忽略
        """
        INSERT OR IGNORE INTO jobs (
            source,
            source_job_id,
            title,
            company,
            salary,
            city,
            experience,
            education,
            company_size,
            industry,
            description,
            job_url
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            job.get("source", ""),  # 写入数据来源
            job.get("source_job_id", ""),  # 写入平台岗位 ID
            job.get("title", ""),  # 写入岗位标题
            job.get("company", ""),  # 写入公司名称
            job.get("salary", ""),  # 写入薪资
            job.get("city", ""),  # 写入城市
            job.get("experience", ""),  # 写入经验要求
            job.get("education", ""),  # 写入学历要求
            job.get("company_size", ""),  # 写入公司规模
            job.get("industry", ""),  # 写入行业
            job.get("description", ""),  # 写入岗位描述
            job.get("job_url", ""),  # 写入岗位链接
        ),
    )  # 插入语句结束

    inserted = cursor.rowcount > 0  # 判断这次是否真的插入了新数据

    conn.commit()  # 提交数据库变更

    conn.close()  # 关闭数据库连接

    return inserted  # 返回是否新插入

#查询数据
def list_jobs(db_path: str, limit: int = 20) -> list[dict]:  # 定义函数：读取最近入库的岗位列表
    conn = sqlite3.connect(db_path)  # 连接 SQLite 数据库

    conn.row_factory = sqlite3.Row  # 设置查询结果可以像字典一样按字段名读取

    cursor = conn.cursor()  # 创建数据库游标

    cursor.execute(  # 执行查询 SQL
        """
        SELECT
            id,
            source,
            source_job_id,
            title,
            company,
            salary,
            city,
            experience,
            education,
            company_size,
            industry,
            description,
            job_url,
            created_at
        FROM jobs
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),  # 传入查询数量限制
    )  # 查询语句结束

    rows = cursor.fetchall()  # 获取查询结果

    conn.close()  # 关闭数据库连接

    jobs = []  # 准备一个列表，用来保存字典形式的岗位

    for row in rows:  # 遍历每一行查询结果
        jobs.append(dict(row))  # 把 sqlite3.Row 转成普通字典并加入列表

    return jobs  # 返回岗位字典列表

#建表添加两个字段

def ensure_filter_columns(db_path: str) -> None:  # 定义函数：确保旧数据库 jobs 表里存在过滤字段
    conn = sqlite3.connect(db_path)  # 连接 SQLite 数据库

    cursor = conn.cursor()  # 创建数据库游标

    cursor.execute("PRAGMA table_info(jobs)")  # 查询 jobs 表当前有哪些字段

    columns = cursor.fetchall()  # 获取字段信息列表

    column_names = {column[1] for column in columns}  # 提取字段名集合

    if "filter_status" not in column_names:  # 如果旧表里没有 filter_status 字段
        cursor.execute("ALTER TABLE jobs ADD COLUMN filter_status TEXT DEFAULT 'pending'")  # 给旧表新增过滤状态字段

    if "filter_reasons" not in column_names:  # 如果旧表里没有 filter_reasons 字段
        cursor.execute("ALTER TABLE jobs ADD COLUMN filter_reasons TEXT")  # 给旧表新增过滤原因字段

    if "review_status" not in column_names:  # 如果旧表没有人工筛选状态字段
        cursor.execute("ALTER TABLE jobs ADD COLUMN review_status TEXT DEFAULT 'pending'")  # 给旧表新增人工筛选状态字段    

    conn.commit()  # 提交数据库结构变更

    conn.close()  # 关闭数据库连接


def list_pending_jobs(db_path: str, limit: int = 100) -> list[dict]:  # 定义函数：读取待过滤的岗位列表
    conn = sqlite3.connect(db_path)  # 连接 SQLite 数据库

    conn.row_factory = sqlite3.Row  # 设置查询结果可以按字段名读取

    cursor = conn.cursor()  # 创建数据库游标

    cursor.execute(  # 执行查询待过滤岗位的 SQL
        """
        SELECT
            id,
            source,
            source_job_id,
            title,
            company,
            salary,
            city,
            experience,
            education,
            company_size,
            industry,
            description,
            job_url,
            filter_status,
            filter_reasons,
            created_at
        FROM jobs
        WHERE filter_status IS NULL OR filter_status = 'pending'
        ORDER BY id ASC
        LIMIT ?
        """,
        (limit,),  # 传入最大读取数量
    )  # 查询语句结束

    rows = cursor.fetchall()  # 获取查询结果

    conn.close()  # 关闭数据库连接

    jobs = []  # 创建岗位列表

    for row in rows:  # 遍历查询结果
        jobs.append(dict(row))  # 把每一行转成字典并加入列表

    return jobs  # 返回待过滤岗位列表


def update_filter_result(db_path: str, job_id: int, status: str, reasons_json: str) -> None:  # 定义函数：更新岗位过滤结果
    conn = sqlite3.connect(db_path)  # 连接 SQLite 数据库

    cursor = conn.cursor()  # 创建数据库游标

    cursor.execute(  # 执行更新过滤结果的 SQL
        """
        UPDATE jobs
        SET
            filter_status = ?,
            filter_reasons = ?
        WHERE id = ?
        """,
        (
            status,  # 写入过滤状态
            reasons_json,  # 写入过滤原因 JSON 字符串
            job_id,  # 指定要更新的岗位 ID
        ),
    )  # 更新语句结束

    conn.commit()  # 提交数据库变更

    conn.close()  # 关闭数据库连接