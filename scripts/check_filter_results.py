#测试清洗数据

import sqlite3  # 导入 sqlite3，用来查询 SQLite 数据库
from pathlib import Path  # 导入 Path，用来计算项目根目录


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录，也就是 scripts 文件夹的上一级
DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 拼出 SQLite 数据库文件路径


def print_rows(title: str, rows: list[tuple]) -> None:  # 定义函数：打印一组查询结果
    print("")  # 打印空行，让输出更清晰

    print(title)  # 打印当前分组标题

    for row in rows:  # 遍历每一行结果
        print(row)  # 打印这一行


def main() -> None:  # 定义主函数，负责查看过滤结果
    conn = sqlite3.connect(DB_PATH)  # 连接 SQLite 数据库

    cursor = conn.cursor()  # 创建数据库游标

    cursor.execute(  # 查询过滤状态统计
        """
        SELECT filter_status, COUNT(*)
        FROM jobs
        GROUP BY filter_status
        ORDER BY filter_status
        """
    )  # 统计 SQL 结束

    stats = cursor.fetchall()  # 获取统计结果

    print_rows("过滤状态统计：", stats)  # 打印过滤状态统计

    cursor.execute(  # 查询最近通过的岗位
        """
        SELECT title, company, salary, city
        FROM jobs
        WHERE filter_status = 'passed'
        ORDER BY id DESC
        LIMIT 10
        """
    )  # 查询通过岗位 SQL 结束

    passed_rows = cursor.fetchall()  # 获取通过岗位结果

    print_rows("最近通过岗位：", passed_rows)  # 打印通过岗位

    cursor.execute(  # 查询最近拒绝的岗位
        """
        SELECT title, company, salary, city, filter_reasons
        FROM jobs
        WHERE filter_status = 'rejected'
        ORDER BY id DESC
        LIMIT 10
        """
    )  # 查询拒绝岗位 SQL 结束

    rejected_rows = cursor.fetchall()  # 获取拒绝岗位结果

    print_rows("最近拒绝岗位：", rejected_rows)  # 打印拒绝岗位

    conn.close()  # 关闭数据库连接


if __name__ == "__main__":  # 判断当前文件是不是被直接运行
    main()  # 如果是直接运行，就执行主函数