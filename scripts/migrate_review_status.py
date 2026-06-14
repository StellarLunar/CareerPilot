import sqlite3  # 导入 sqlite3，用来连接 SQLite 数据库
import sys  # 导入 sys，用来修改 Python 模块搜索路径
from pathlib import Path  # 导入 Path，用来处理项目路径


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录 CareerPilot
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 模块搜索路径

DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 定义数据库文件路径


def column_exists(cursor: sqlite3.Cursor, table_name: str, column_name: str) -> bool:  # 定义函数，用来判断某个字段是否已经存在
    cursor.execute(f"PRAGMA table_info({table_name})")  # 读取指定数据表的字段信息
    columns = cursor.fetchall()  # 获取字段信息列表
    column_names = [column[1] for column in columns]  # 从字段信息里取出字段名
    return column_name in column_names  # 判断目标字段名是否存在


def main() -> None:  # 定义主函数，负责执行迁移
    if not DB_PATH.exists():  # 判断数据库文件是否存在
        print(f"数据库不存在：{DB_PATH}")  # 如果数据库不存在，就打印提示
        return  # 数据库不存在时直接结束程序

    conn = sqlite3.connect(str(DB_PATH))  # 连接 SQLite 数据库

    try:  # 使用 try，确保最后可以关闭数据库连接
        cursor = conn.cursor()  # 创建数据库游标

        if column_exists(cursor, "jobs", "review_status"):  # 判断 review_status 字段是否已经存在
            print("review_status 字段已存在，无需迁移")  # 如果字段已存在，就打印提示
            return  # 字段已存在时直接结束程序

        cursor.execute("ALTER TABLE jobs ADD COLUMN review_status TEXT DEFAULT 'pending'")  # 给 jobs 表新增人工筛选状态字段
        conn.commit()  # 提交数据库修改

        print("review_status 字段迁移完成")  # 打印迁移成功提示

    finally:  # 不管成功还是失败，都会执行这里
        conn.close()  # 关闭数据库连接


if __name__ == "__main__":  # 判断当前文件是否是直接运行
    main()  # 直接运行时执行主函数