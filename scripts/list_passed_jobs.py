import sqlite3  # 导入 sqlite3，用来连接 SQLite 数据库
import sys  # 导入 sys，用来临时添加项目根目录到模块搜索路径
from pathlib import Path  # 导入 Path，用来处理项目路径


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录，也就是 CareerPilot 目录
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 模块搜索路径

DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 定义数据库文件路径


def main() -> None:  # 定义主函数，负责查询并打印通过过滤的岗位
    if not DB_PATH.exists():  # 判断数据库文件是否存在
        print(f"数据库不存在：{DB_PATH}")  # 如果数据库不存在，就打印提示
        return  # 数据库不存在时直接结束程序

    conn = sqlite3.connect(str(DB_PATH))  # 连接 SQLite 数据库

    try:  # 使用 try，确保最后一定能关闭数据库连接
        cursor = conn.cursor()  # 创建数据库游标，用来执行 SQL

        cursor.execute(  # 执行查询通过过滤岗位的 SQL
            """
            SELECT id, title, company, salary, city, experience, education, job_url
            FROM jobs
            WHERE filter_status = 'passed'
            ORDER BY id DESC
            LIMIT 50
            """
        )  # 查询最近 50 条通过过滤的岗位

        rows = cursor.fetchall()  # 读取所有查询结果

        if not rows:  # 如果没有查到任何通过岗位
            print("暂无通过过滤的岗位")  # 打印空结果提示
            return  # 没有数据时直接结束程序

        print(f"通过过滤岗位数量：{len(rows)}")  # 打印本次展示的岗位数量
        print("-" * 80)  # 打印分隔线，让结果更清楚

        for index, row in enumerate(rows, start=1):  # 遍历每一条岗位记录，并生成序号
            job_id, title, company, salary, city, experience, education, job_url = row  # 拆分岗位字段

            print(f"{index}. [{job_id}] {title}")  # 打印岗位序号、数据库 ID 和岗位名称
            print(f"   公司：{company}")  # 打印公司名称
            print(f"   薪资：{salary}")  # 打印岗位薪资
            print(f"   城市：{city}")  # 打印岗位城市
            print(f"   经验：{experience}")  # 打印经验要求
            print(f"   学历：{education}")  # 打印学历要求
            print(f"   链接：{job_url}")  # 打印岗位详情页链接
            print("-" * 80)  # 打印每条岗位之间的分隔线

    finally:  # 不管查询成功还是失败，都会执行这里
        conn.close()  # 关闭数据库连接


if __name__ == "__main__":  # 判断当前文件是否是直接运行
    main()  # 直接运行时执行主函数