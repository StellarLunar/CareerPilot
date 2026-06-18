from pathlib import Path  # 导入 Path，用来定位项目根目录和数据库文件路径

import sqlite3  # 导入 sqlite3，用来操作本地 SQLite 数据库


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取 CareerPilot 项目根目录

DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 拼出 SQLite 数据库文件路径


def column_exists(cursor: sqlite3.Cursor, table_name: str, column_name: str) -> bool:  # 定义检查字段是否存在的函数
    cursor.execute(f"PRAGMA table_info({table_name})")  # 读取指定表的字段结构
    columns = cursor.fetchall()  # 获取表结构查询结果
    return any(column[1] == column_name for column in columns)  # 判断目标字段名是否已经存在


def add_column_if_missing(cursor: sqlite3.Cursor, table_name: str, column_name: str, column_sql: str) -> None:  # 定义缺字段时新增字段的函数
    if column_exists(cursor, table_name, column_name):  # 如果字段已经存在
        print(f"字段已存在，跳过: {table_name}.{column_name}")  # 打印跳过提示
        return  # 直接结束当前字段处理

    cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_sql}")  # 执行新增字段 SQL
    print(f"字段已新增: {table_name}.{column_name}")  # 打印新增成功提示


def main() -> None:  # 定义迁移主函数
    if not DB_PATH.exists():  # 判断数据库文件是否不存在
        raise FileNotFoundError(f"数据库不存在: {DB_PATH}")  # 数据库不存在时抛出明确错误

    conn = sqlite3.connect(str(DB_PATH))  # 连接 SQLite 数据库

    try:  # 开始数据库迁移流程
        cursor = conn.cursor()  # 创建数据库游标

        add_column_if_missing(cursor, "resumes", "parent_resume_id", "parent_resume_id INTEGER")  # 新增来源基础简历 ID 字段

        add_column_if_missing(cursor, "resumes", "target_job_id", "target_job_id INTEGER")  # 新增绑定岗位 ID 字段

        add_column_if_missing(cursor, "resumes", "resume_type", "resume_type TEXT NOT NULL DEFAULT 'base'")  # 新增简历类型字段

        add_column_if_missing(cursor, "resumes", "version_name", "version_name TEXT")  # 新增版本展示名字段

        cursor.execute("UPDATE resumes SET resume_type = 'base' WHERE resume_type IS NULL OR resume_type = ''")  # 修复旧数据的简历类型

        cursor.execute("UPDATE resumes SET version_name = name WHERE version_name IS NULL OR version_name = ''")  # 用简历名称补齐旧数据版本名

        cursor.execute("CREATE INDEX IF NOT EXISTS idx_resumes_parent_resume_id ON resumes(parent_resume_id)")  # 给来源简历字段创建索引

        cursor.execute("CREATE INDEX IF NOT EXISTS idx_resumes_target_job_id ON resumes(target_job_id)")  # 给绑定岗位字段创建索引

        cursor.execute("CREATE INDEX IF NOT EXISTS idx_resumes_resume_type ON resumes(resume_type)")  # 给简历类型字段创建索引

        conn.commit()  # 提交数据库修改

        print(f"简历定制字段迁移完成: {DB_PATH}")  # 打印迁移完成提示

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接


if __name__ == "__main__":  # 判断当前脚本是否被直接运行
    main()  # 直接运行时执行迁移主函数