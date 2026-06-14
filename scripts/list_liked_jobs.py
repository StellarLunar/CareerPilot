import sqlite3  # 导入 sqlite3，用来连接 SQLite 数据库
import sys  # 导入 sys，用来修改 Python 模块搜索路径
from pathlib import Path  # 导入 Path，用来处理项目路径


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录 CareerPilot
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 模块搜索路径

DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 定义数据库文件路径


def main() -> None:  # 定义主函数，负责查询想投岗位
    if not DB_PATH.exists():  # 判断数据库文件是否存在
        print(f"数据库不存在：{DB_PATH}")  # 如果数据库不存在，就打印提示
        return  # 数据库不存在时直接结束程序

    conn = sqlite3.connect(str(DB_PATH))  # 连接 SQLite 数据库

    try:  # 使用 try，确保最后关闭数据库连接
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute(  # 查询人工标记为 liked 的岗位
            """
            SELECT id, title, company, salary, city, experience, education, job_url
            FROM jobs
            WHERE review_status = 'liked'
            ORDER BY id DESC
            LIMIT 50
            """
        )  # SQL 查询结束

        rows = cursor.fetchall()  # 获取查询结果

        if not rows:  # 如果没有查询到想投岗位
            print("暂无想投岗位")  # 打印空结果提示
            return  # 没有数据时结束程序

        print(f"想投岗位数量：{len(rows)}")  # 打印查询到的岗位数量
        print("-" * 80)  # 打印分隔线

        for index, row in enumerate(rows, start=1):  # 遍历岗位结果并生成序号
            job_id, title, company, salary, city, experience, education, job_url = row  # 拆分字段

            print(f"{index}. [{job_id}] {title}")  # 打印岗位序号、ID、标题
            print(f"   公司：{company}")  # 打印公司名称
            print(f"   薪资：{salary}")  # 打印薪资
            print(f"   城市：{city}")  # 打印城市
            print(f"   经验：{experience}")  # 打印经验要求
            print(f"   学历：{education}")  # 打印学历要求
            print(f"   链接：{job_url}")  # 打印岗位链接
            print("-" * 80)  # 打印分隔线

    finally:  # 无论成功失败都会执行
        conn.close()  # 关闭数据库连接


if __name__ == "__main__":  # 判断是否直接运行当前脚本
    main()  # 执行主函数