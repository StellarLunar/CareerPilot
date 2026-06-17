#负责 SQLite 连接、DB_PATH、row_to_dict

from pathlib import Path  # 导入 Path，用来定位项目根目录和数据库文件路径

import sqlite3  # 导入 sqlite3，用来连接本地 SQLite 数据库

from fastapi import HTTPException  # 导入 HTTPException，用来在数据库缺失时返回接口错误


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取 CareerPilot 项目根目录

DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 拼出 SQLite 数据库文件路径


def get_db_connection() -> sqlite3.Connection:  # 定义函数，用来创建 SQLite 数据库连接
    if not DB_PATH.exists():  # 判断数据库文件是否不存在
        raise HTTPException(status_code=500, detail=f"数据库不存在: {DB_PATH}")  # 返回数据库缺失错误

    conn = sqlite3.connect(str(DB_PATH))  # 连接 SQLite 数据库

    conn.row_factory = sqlite3.Row  # 让查询结果可以按字段名读取

    return conn  # 返回数据库连接对象


def row_to_dict(row: sqlite3.Row) -> dict:  # 定义函数，把 SQLite 行对象转成普通字典
    return dict(row)  # 返回普通 Python 字典