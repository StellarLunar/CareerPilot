from pathlib import Path  # 导入 Path，用来定位项目根目录和数据库路径

import sqlite3  # 导入 sqlite3，用来操作本地 SQLite 数据库


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取 CareerPilot 项目根目录

DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 拼出 SQLite 数据库文件路径


def main() -> None:  # 定义主函数，用来执行简历表迁移
    if not DB_PATH.exists():  # 判断数据库文件是否不存在
        raise FileNotFoundError(f"数据库不存在: {DB_PATH}")  # 如果数据库不存在，就抛出错误提醒用户

    conn = sqlite3.connect(str(DB_PATH))  # 连接 SQLite 数据库

    try:  # 开始数据库迁移流程
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute(  # 执行创建 resumes 表的 SQL
            """
            CREATE TABLE IF NOT EXISTS resumes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                content TEXT NOT NULL,
                content_format TEXT NOT NULL DEFAULT 'markdown',
                status TEXT NOT NULL DEFAULT 'inactive',
                source TEXT NOT NULL DEFAULT 'manual',
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """  # 创建简历表，保存简历名称、正文、格式、状态、来源、备注和时间
        )  # 创建 resumes 表结束

        cursor.execute(  # 执行创建状态索引的 SQL
            """
            CREATE INDEX IF NOT EXISTS idx_resumes_status
            ON resumes(status)
            """  # 给 status 字段创建索引，方便快速查询 active 简历
        )  # 创建状态索引结束

        cursor.execute(  # 执行创建唯一 active 简历索引的 SQL
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_resumes_only_one_active
            ON resumes(status)
            WHERE status = 'active'
            """  # 限制数据库里同一时间最多只能有一份 active 简历
        )  # 创建唯一 active 索引结束

        conn.commit()  # 提交数据库迁移

        print(f"简历表迁移完成: {DB_PATH}")  # 打印迁移成功信息

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接


if __name__ == "__main__":  # 判断当前文件是否被直接运行
    main()  # 直接运行时执行主函数