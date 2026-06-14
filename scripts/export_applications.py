#投递记录导出
import csv  # 导入 csv，用来生成 CSV 文件
import sqlite3  # 导入 sqlite3，用来查询 SQLite 数据库
from pathlib import Path  # 导入 Path，用来处理文件路径


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取 CareerPilot 项目根目录
DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 定义数据库文件路径
EXPORT_DIR = PROJECT_ROOT / "data" / "exports"  # 定义导出目录路径
EXPORT_PATH = EXPORT_DIR / "application_records.csv"  # 定义投递记录导出路径


def main() -> None:  # 定义程序主函数
    if not DB_PATH.exists():  # 判断数据库文件是否存在
        print(f"数据库不存在：{DB_PATH}")  # 打印数据库不存在提示
        return  # 结束程序

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)  # 创建导出目录

    conn = sqlite3.connect(str(DB_PATH))  # 连接 SQLite 数据库

    try:  # 开始执行数据库查询
        cursor = conn.cursor()  # 创建数据库游标

        sql = (  # 定义投递记录查询语句
            "SELECT "  # 开始定义查询字段
            "id, "  # 查询岗位 ID
            "title, "  # 查询岗位名称
            "company, "  # 查询公司名称
            "salary, "  # 查询岗位薪资
            "city, "  # 查询工作城市
            "application_status, "  # 查询投递状态
            "applied_at, "  # 查询首次投递时间
            "notes, "  # 查询岗位备注
            "job_url "  # 查询岗位链接
            "FROM jobs "  # 指定查询 jobs 表
            "WHERE application_status != 'not_applied' "  # 只导出已经进入投递流程的岗位
            "ORDER BY applied_at DESC, id DESC"  # 按投递时间和岗位 ID 倒序排列
        )  # 查询语句定义结束

        cursor.execute(sql)  # 执行投递记录查询
        rows = cursor.fetchall()  # 获取全部查询结果

        headers = [  # 定义 CSV 文件表头
            "id",  # 数据库岗位 ID
            "title",  # 岗位名称
            "company",  # 公司名称
            "salary",  # 岗位薪资
            "city",  # 工作城市
            "application_status",  # 当前投递状态
            "applied_at",  # 首次投递时间
            "notes",  # 岗位备注
            "job_url",  # 岗位链接
        ]  # CSV 表头定义结束

        with open(EXPORT_PATH, "w", encoding="utf-8-sig", newline="") as file:  # 创建支持 Excel 中文显示的 CSV 文件
            writer = csv.writer(file)  # 创建 CSV 写入器
            writer.writerow(headers)  # 写入 CSV 表头
            writer.writerows(rows)  # 写入全部投递记录

        print(f"导出数量：{len(rows)} 条")  # 打印导出的记录数量
        print(f"导出完成：{EXPORT_PATH}")  # 打印导出文件路径

    finally:  # 无论导出成功还是失败都会执行
        conn.close()  # 关闭数据库连接


if __name__ == "__main__":  # 判断脚本是否被直接运行
    main()  # 执行程序主函数