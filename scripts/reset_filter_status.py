import sqlite3  # 导入 sqlite3，用来操作 SQLite 数据库
from pathlib import Path  # 导入 Path，用来计算项目根目录


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录，也就是 scripts 文件夹的上一级
DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 拼出 SQLite 数据库文件路径


def main() -> None:  # 定义主函数，负责重置过滤状态
    conn = sqlite3.connect(DB_PATH)  # 连接 SQLite 数据库

    cursor = conn.cursor()  # 创建数据库游标

    cursor.execute(  # 执行更新 SQL
        """
        UPDATE jobs
        SET
            filter_status = 'pending',
            filter_reasons = NULL
        """
    )  # 更新 SQL 结束

    affected_rows = cursor.rowcount  # 获取被更新的行数

    conn.commit()  # 提交数据库变更

    conn.close()  # 关闭数据库连接

    print(f"过滤状态已重置，共影响 {affected_rows} 条岗位")  # 打印重置结果


if __name__ == "__main__":  # 判断当前文件是不是被直接运行
    main()  # 如果是直接运行，就执行主函数