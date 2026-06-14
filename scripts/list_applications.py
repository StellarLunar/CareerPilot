import argparse  # 导入 argparse，用来读取命令行参数
import sqlite3  # 导入 sqlite3，用来查询 SQLite 数据库
from pathlib import Path  # 导入 Path，用来处理项目路径


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取 CareerPilot 项目根目录
DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 定义数据库文件路径

APPLICATION_STATUSES = [  # 定义允许查询的投递状态
    "all",  # 查询全部投递状态
    "not_applied",  # 查询尚未投递的岗位
    "applied",  # 查询已经投递的岗位
    "interviewing",  # 查询正在面试的岗位
    "rejected",  # 查询已经被拒绝的岗位
    "offered",  # 查询已经收到录用通知的岗位
]  # 状态列表定义结束


def parse_args() -> argparse.Namespace:  # 定义命令行参数解析函数
    parser = argparse.ArgumentParser(description="查询岗位投递进度")  # 创建参数解析器
    parser.add_argument("--status", choices=APPLICATION_STATUSES, default="all", help="需要查询的投递状态")  # 添加状态参数
    parser.add_argument("--limit", type=int, default=50, help="最多显示多少条岗位")  # 添加显示数量参数
    return parser.parse_args()  # 返回解析后的参数


def main() -> None:  # 定义程序主函数
    args = parse_args()  # 读取命令行参数

    if not DB_PATH.exists():  # 判断数据库文件是否存在
        print(f"数据库不存在：{DB_PATH}")  # 打印数据库不存在提示
        return  # 结束程序

    conn = sqlite3.connect(str(DB_PATH))  # 连接 SQLite 数据库

    try:  # 开始执行数据库查询
        cursor = conn.cursor()  # 创建数据库游标

        sql = (  # 定义岗位查询语句
            "SELECT id, title, company, salary, city, "  # 查询岗位基础信息
            "application_status, applied_at, notes "  # 查询投递状态、时间和备注
            "FROM jobs "  # 指定查询 jobs 表
        )  # 基础查询语句定义结束

        params = []  # 创建 SQL 参数列表

        if args.status != "all":  # 判断是否只查询指定状态
            sql += "WHERE application_status = ? "  # 添加投递状态筛选条件
            params.append(args.status)  # 添加投递状态参数

        sql += "ORDER BY id DESC LIMIT ?"  # 按岗位 ID 倒序并限制数量
        params.append(max(1, args.limit))  # 添加显示数量参数，并保证至少为 1

        cursor.execute(sql, params)  # 执行参数化查询
        rows = cursor.fetchall()  # 获取全部查询结果

        if not rows:  # 判断是否没有查到岗位
            print(f"没有找到状态为 {args.status} 的岗位")  # 打印空结果提示
            return  # 结束程序

        print(f"查询状态：{args.status}")  # 打印本次查询的状态
        print(f"岗位数量：{len(rows)}")  # 打印查询到的岗位数量
        print("-" * 80)  # 打印分隔线

        for index, row in enumerate(rows, start=1):  # 遍历查询结果
            job_id, title, company, salary, city, status, applied_at, notes = row  # 拆分岗位字段
            print(f"{index}. [{job_id}] {title}")  # 打印岗位序号、ID 和名称
            print(f"   公司：{company or '未知'}")  # 打印公司名称
            print(f"   薪资：{salary or '未知'}")  # 打印岗位薪资
            print(f"   城市：{city or '未知'}")  # 打印工作城市
            print(f"   投递状态：{status or 'not_applied'}")  # 打印投递状态
            print(f"   首次投递时间：{applied_at or '尚未投递'}")  # 打印首次投递时间
            print(f"   备注：{notes or '无'}")  # 打印岗位备注
            print("-" * 80)  # 打印岗位分隔线

    finally:  # 无论查询成功还是失败都会执行
        conn.close()  # 关闭数据库连接


if __name__ == "__main__":  # 判断脚本是否被直接运行
    main()  # 执行主函数