import argparse  # 导入 argparse，用来读取命令行参数
import sqlite3  # 导入 sqlite3，用来连接 SQLite 数据库
import sys  # 导入 sys，用来修改 Python 模块搜索路径
from pathlib import Path  # 导入 Path，用来处理项目路径


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录 CareerPilot
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 模块搜索路径

DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 定义数据库文件路径
ALLOWED_STATUS = {"pending", "liked", "ignored"}  # 定义允许的人工筛选状态


def parse_args() -> argparse.Namespace:  # 定义函数，用来解析命令行参数
    parser = argparse.ArgumentParser(description="标记岗位人工筛选状态")  # 创建命令行参数解析器

    parser.add_argument("--id", type=int, required=True, help="岗位在数据库里的 ID")  # 添加岗位 ID 参数
    parser.add_argument("--status", required=True, choices=sorted(ALLOWED_STATUS), help="人工筛选状态")  # 添加状态参数

    return parser.parse_args()  # 返回解析后的参数对象


def main() -> None:  # 定义主函数，负责更新岗位状态
    args = parse_args()  # 读取命令行参数

    if not DB_PATH.exists():  # 判断数据库文件是否存在
        print(f"数据库不存在：{DB_PATH}")  # 如果数据库不存在，就打印提示
        return  # 数据库不存在时直接结束程序

    conn = sqlite3.connect(str(DB_PATH))  # 连接 SQLite 数据库

    try:  # 使用 try，确保最后能关闭数据库连接
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute(  # 执行更新岗位人工筛选状态的 SQL
            """
            UPDATE jobs
            SET review_status = ?
            WHERE id = ?
            """,
            (args.status, args.id),  # 传入新的状态和岗位 ID
        )  # SQL 执行结束

        conn.commit()  # 提交数据库修改

        if cursor.rowcount == 0:  # 如果没有任何行被更新，说明岗位 ID 不存在
            print(f"没有找到岗位 ID：{args.id}")  # 打印未找到提示
            return  # 没找到时直接结束程序

        print(f"岗位 {args.id} 已标记为：{args.status}")  # 打印标记成功提示

    finally:  # 不管成功还是失败，都会执行这里
        conn.close()  # 关闭数据库连接


if __name__ == "__main__":  # 判断当前文件是否是直接运行
    main()  # 直接运行时执行主函数