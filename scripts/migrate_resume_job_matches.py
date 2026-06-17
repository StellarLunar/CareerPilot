from pathlib import Path  # 导入 Path，用来定位项目根目录和数据库路径

import sqlite3  # 导入 sqlite3，用来操作本地 SQLite 数据库


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取 CareerPilot 项目根目录

DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 拼出 SQLite 数据库文件路径


def main() -> None:  # 定义主函数，用来执行简历岗位匹配表迁移
    if not DB_PATH.exists():  # 判断数据库文件是否不存在
        raise FileNotFoundError(f"数据库不存在: {DB_PATH}")  # 如果数据库不存在，就抛出错误提醒用户

    conn = sqlite3.connect(str(DB_PATH))  # 连接 SQLite 数据库

    try:  # 开始数据库迁移流程
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute(  # 执行创建 resume_job_matches 表的 SQL
            """
            CREATE TABLE IF NOT EXISTS resume_job_matches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                resume_id INTEGER NOT NULL,
                job_id INTEGER NOT NULL,
                model TEXT,
                score INTEGER,
                grade TEXT,
                match_summary TEXT,
                strengths TEXT,
                risks TEXT,
                rewrite_suggestions TEXT,
                raw_response TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (resume_id) REFERENCES resumes(id),
                FOREIGN KEY (job_id) REFERENCES jobs(id)
            )
            """  # 创建简历岗位匹配表，保存某份简历和某个岗位的 AI 匹配结果
        )  # 创建 resume_job_matches 表结束

        cursor.execute(  # 执行创建岗位索引的 SQL
            """
            CREATE INDEX IF NOT EXISTS idx_resume_job_matches_job_id
            ON resume_job_matches(job_id)
            """  # 给 job_id 创建索引，方便按岗位查询匹配历史
        )  # 创建岗位索引结束

        cursor.execute(  # 执行创建简历索引的 SQL
            """
            CREATE INDEX IF NOT EXISTS idx_resume_job_matches_resume_id
            ON resume_job_matches(resume_id)
            """  # 给 resume_id 创建索引，方便按简历查询匹配历史
        )  # 创建简历索引结束

        cursor.execute(  # 执行创建复合索引的 SQL
            """
            CREATE INDEX IF NOT EXISTS idx_resume_job_matches_resume_job
            ON resume_job_matches(resume_id, job_id)
            """  # 给 resume_id 和 job_id 创建复合索引，方便查询某份简历和某个岗位的匹配历史
        )  # 创建复合索引结束

        conn.commit()  # 提交数据库迁移

        print(f"简历岗位匹配表迁移完成: {DB_PATH}")  # 打印迁移成功信息

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接


if __name__ == "__main__":  # 判断当前文件是否被直接运行
    main()  # 直接运行时执行主函数