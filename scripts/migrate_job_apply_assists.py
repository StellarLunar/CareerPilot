from pathlib import Path  # 导入路径工具，用来定位项目根目录和数据库文件
import sqlite3  # 导入 SQLite 客户端，用来执行迁移 SQL


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 计算项目根目录
DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 拼出本地 SQLite 数据库路径


def migrate() -> None:  # 定义迁移入口函数
    conn = sqlite3.connect(DB_PATH)  # 连接本地 CareerPilot 数据库
    try:  # 开始执行迁移，确保最后能关闭连接
        cursor = conn.cursor()  # 创建数据库游标
        cursor.execute(  # 创建半自动投递辅助记录表
            """
            CREATE TABLE IF NOT EXISTS job_apply_assists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                resume_id INTEGER,
                greeting_text TEXT NOT NULL,
                assist_status TEXT NOT NULL DEFAULT 'generated',
                error_message TEXT,
                model TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (job_id) REFERENCES jobs(id),
                FOREIGN KEY (resume_id) REFERENCES resumes(id)
            )
            """
        )
        cursor.execute(  # 给岗位 ID 建索引，方便按岗位查最近的辅助记录
            "CREATE INDEX IF NOT EXISTS idx_job_apply_assists_job_id "
            "ON job_apply_assists(job_id)"
        )
        cursor.execute(  # 给简历 ID 建索引，方便后续追踪某份简历的投递辅助记录
            "CREATE INDEX IF NOT EXISTS idx_job_apply_assists_resume_id "
            "ON job_apply_assists(resume_id)"
        )
        cursor.execute(  # 给辅助状态建索引，方便后续筛选 blocked、filled 等状态
            "CREATE INDEX IF NOT EXISTS idx_job_apply_assists_status "
            "ON job_apply_assists(assist_status)"
        )
        conn.commit()  # 提交迁移
    finally:  # 无论迁移成功或失败都关闭连接
        conn.close()


if __name__ == "__main__":  # 允许直接用 python scripts/migrate_job_apply_assists.py 执行
    migrate()  # 执行迁移
    print("job_apply_assists migration complete")  # 输出成功提示
