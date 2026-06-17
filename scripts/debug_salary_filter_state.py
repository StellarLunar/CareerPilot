#修bug，过滤规则
import json  # 导入 json，用来解析过滤原因
import sqlite3  # 导入 sqlite3，用来读取数据库
import sys  # 导入 sys，用来添加项目根目录
from pathlib import Path  # 导入 Path，用来处理路径


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取 CareerPilot 项目根目录
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 模块搜索路径

from core.rules import filter_job, load_filter_config  # 导入过滤函数和配置加载函数


DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 定义数据库路径
CONFIG_PATH = PROJECT_ROOT / "config" / "filter_rules.json"  # 定义过滤规则配置路径


def main() -> None:  # 定义主函数
    config = load_filter_config(str(CONFIG_PATH))  # 加载当前 JSON 过滤配置

    print(f"当前最低薪资规则：{config.min_salary_k}K")  # 打印当前最低薪资规则
    print("-" * 80)  # 打印分隔线

    conn = sqlite3.connect(str(DB_PATH))  # 连接数据库

    try:  # 开始查询数据库
        conn.row_factory = sqlite3.Row  # 让查询结果可以按字段名读取
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute(  # 查询最近通过过滤的岗位
            """
            SELECT id, title, salary, filter_status, filter_reasons
            FROM jobs
            WHERE filter_status = 'passed'
            ORDER BY id DESC
            LIMIT 30
            """
        )  # 查询结束

        rows = cursor.fetchall()  # 获取查询结果

        for row in rows:  # 遍历每个通过岗位
            job = dict(row)  # 把数据库行转换成字典
            result = filter_job(job, config)  # 用当前规则重新判断这条岗位

            print(f"ID：{job['id']}")  # 打印岗位 ID
            print(f"标题：{job['title']}")  # 打印岗位标题
            print(f"薪资：{job['salary']}")  # 打印岗位薪资
            print(f"数据库状态：{job['filter_status']}")  # 打印数据库里的过滤状态
            print(f"当前规则判断：{'通过' if result.passed else '拒绝'}")  # 打印当前规则重新判断结果
            print(f"当前拒绝原因：{json.dumps(result.reasons, ensure_ascii=False)}")  # 打印当前规则拒绝原因
            print("-" * 80)  # 打印分隔线

    finally:  # 无论成功失败都执行
        conn.close()  # 关闭数据库连接


if __name__ == "__main__":  # 判断脚本是否直接运行
    main()  # 执行主函数