#导出测试

import argparse  # 导入 argparse，用来读取命令行参数
import csv  # 导入 csv，用来生成 CSV 文件
import json  # 导入 json，用来解析数据库里保存的过滤原因
import sqlite3  # 导入 sqlite3，用来读取 SQLite 数据库
import sys  # 导入 sys，用来修改 Python 模块搜索路径
from pathlib import Path  # 导入 Path，用来处理文件路径


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取 CareerPilot 项目根目录
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 模块搜索路径

DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 定义数据库文件路径
EXPORT_DIR = PROJECT_ROOT / "data" / "exports"  # 定义导出文件夹路径


def parse_args() -> argparse.Namespace:  # 定义命令行参数解析函数
    parser = argparse.ArgumentParser(description="导出筛选后的岗位")  # 创建命令行参数解析器
    parser.add_argument(  # 添加导出类型参数
        "--type",  # 定义命令行参数名称
        dest="export_type",  # 将参数值保存到 export_type 属性
        choices=["passed", "liked", "rejected"],  # 限制参数只能是 passed、liked 或 rejected
        default="passed",  # 不传参数时默认导出自动过滤通过的岗位
        help="导出类型：passed 表示过滤通过，liked 表示人工想投，rejected 表示过滤拒绝",  # 定义参数帮助说明
    )  # 参数定义结束
    return parser.parse_args()  # 返回解析完成的参数


def format_filter_reasons(raw_reasons: str | None) -> str:  # 定义函数，把过滤原因 JSON 转成适合人工阅读的文本
    if not raw_reasons:  # 如果数据库里没有保存过滤原因
        return ""  # 返回空字符串，避免 CSV 里出现 None

    try:  # 尝试按 JSON 解析过滤原因
        reasons = json.loads(raw_reasons)  # 把 JSON 字符串解析成 Python 对象
    except json.JSONDecodeError:  # 如果过滤原因不是合法 JSON
        return str(raw_reasons)  # 保留原始内容，方便排查异常数据

    if isinstance(reasons, list):  # 如果过滤原因是列表
        return "；".join(str(reason) for reason in reasons)  # 用中文分号拼成一段可读文本

    return str(reasons)  # 如果解析结果不是列表，就转成字符串保留


def main() -> None:  # 定义主函数
    args = parse_args()  # 读取命令行参数

    if not DB_PATH.exists():  # 判断数据库文件是否存在
        print(f"数据库不存在：{DB_PATH}")  # 打印数据库不存在提示
        return  # 结束程序

    export_settings = {  # 定义不同导出类型对应的查询条件
        "passed": ("filter_status", "passed", "passed_jobs.csv"),  # 定义自动过滤通过岗位的设置
        "liked": ("review_status", "liked", "liked_jobs.csv"),  # 定义人工想投岗位的设置
        "rejected": ("filter_status", "rejected", "rejected_jobs.csv"),  # 定义自动过滤拒绝岗位的设置
    }  # 导出设置定义结束

    status_column, status_value, file_name = export_settings[args.export_type]  # 读取当前导出类型的设置
    export_path = EXPORT_DIR / file_name  # 生成最终导出文件路径

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)  # 创建导出目录

    conn = sqlite3.connect(str(DB_PATH))  # 连接 SQLite 数据库

    try:  # 开始数据库操作
        cursor = conn.cursor()  # 创建数据库游标

        if args.export_type == "rejected":  # 如果本次导出的是过滤拒绝岗位
            sql = (  # 使用多个字符串组成 rejected 查询语句，避免注释进入 SQL 内容
                "SELECT "  # 开始定义需要查询的字段
                "id, "  # 查询岗位 ID
                "title, "  # 查询岗位名称
                "company, "  # 查询公司名称
                "salary, "  # 查询岗位薪资
                "city, "  # 查询工作城市
                "experience, "  # 查询经验要求
                "education, "  # 查询学历要求
                "company_size, "  # 查询公司规模
                "industry, "  # 查询所属行业
                "filter_reasons, "  # 查询过滤拒绝原因
                "description, "  # 查询完整岗位描述
                "job_url "  # 查询岗位链接
                "FROM jobs "  # 指定查询 jobs 表
                f"WHERE {status_column} = ? "  # 根据导出类型筛选岗位状态
                "ORDER BY id DESC"  # 按岗位 ID 从大到小排序
            )  # rejected SQL 查询语句定义结束
        else:  # 如果本次导出的是 passed 或 liked
            sql = (  # 使用多个字符串组成原有查询语句，避免注释进入 SQL 内容
                "SELECT "  # 开始定义需要查询的字段
                "id, "  # 查询岗位 ID
                "title, "  # 查询岗位名称
                "company, "  # 查询公司名称
                "salary, "  # 查询岗位薪资
                "city, "  # 查询工作城市
                "experience, "  # 查询经验要求
                "education, "  # 查询学历要求
                "company_size, "  # 查询公司规模
                "industry, "  # 查询所属行业
                "job_url "  # 查询岗位链接
                "FROM jobs "  # 指定查询 jobs 表
                f"WHERE {status_column} = ? "  # 根据导出类型筛选岗位状态
                "ORDER BY id DESC"  # 按岗位 ID 从大到小排序
            )  # 原有 SQL 查询语句定义结束

        cursor.execute(sql, (status_value,))  # 执行参数化查询
        rows = cursor.fetchall()  # 获取全部查询结果

        if args.export_type == "rejected":  # 如果本次导出的是过滤拒绝岗位
            rows = [  # 重新整理 rejected 行数据
                (  # 构造单条 CSV 数据
                    row[0],  # 岗位 ID
                    row[1],  # 岗位名称
                    row[2],  # 公司名称
                    row[3],  # 岗位薪资
                    row[4],  # 工作城市
                    row[5],  # 经验要求
                    row[6],  # 学历要求
                    row[7],  # 公司规模
                    row[8],  # 所属行业
                    format_filter_reasons(row[9]),  # 把过滤原因转成可读文本
                    row[10],  # 完整岗位描述
                    row[11],  # 岗位链接
                )  # 单条 CSV 数据构造结束
                for row in rows  # 遍历数据库查询结果
            ]  # rejected 行数据整理结束
            headers = [  # 定义 rejected CSV 表头
                "id",  # 数据库岗位 ID
                "title",  # 岗位名称
                "company",  # 公司名称
                "salary",  # 岗位薪资
                "city",  # 工作城市
                "experience",  # 经验要求
                "education",  # 学历要求
                "company_size",  # 公司规模
                "industry",  # 所属行业
                "filter_reasons",  # 过滤拒绝原因
                "description",  # 完整岗位描述
                "job_url",  # 岗位链接
            ]  # rejected CSV 表头定义结束
        else:  # 如果本次导出的是 passed 或 liked
            headers = [  # 定义原有 CSV 表头
                "id",  # 数据库岗位 ID
                "title",  # 岗位名称
                "company",  # 公司名称
                "salary",  # 岗位薪资
                "city",  # 工作城市
                "experience",  # 经验要求
                "education",  # 学历要求
                "company_size",  # 公司规模
                "industry",  # 所属行业
                "job_url",  # 岗位链接
            ]  # 原有 CSV 表头定义结束

        with open(export_path, "w", encoding="utf-8-sig", newline="") as file:  # 创建能够被 Excel 正确识别的 CSV 文件
            writer = csv.writer(file)  # 创建 CSV 写入器
            writer.writerow(headers)  # 写入 CSV 表头
            writer.writerows(rows)  # 写入全部岗位数据

        print(f"导出类型：{args.export_type}")  # 打印本次导出类型
        print(f"导出数量：{len(rows)} 条")  # 打印岗位数量
        print(f"导出完成：{export_path}")  # 打印导出文件路径

    finally:  # 无论查询是否成功都会执行
        conn.close()  # 关闭数据库连接


if __name__ == "__main__":  # 判断当前文件是否被直接运行
    main()  # 执行主函数
