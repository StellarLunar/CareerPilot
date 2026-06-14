#完整采集测试


import argparse  # 导入 argparse，用来读取命令行参数
import json  # 导入 json，用来把采集结果打印成 JSON
import sys  # 导入 sys，用来临时修改 Python 的模块搜索路径
from pathlib import Path  # 导入 Path，用来计算项目根目录


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录，也就是 scripts 文件夹的上一级
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 搜索路径，让脚本能导入项目模块


from boss.scraper import crawl_boss_jobs  # 从 boss.scraper 导入完整 BOSS 采集函数
from boss.cities import get_city_code  # 从 boss.cities 导入城市名转城市代码函数
from core.db import init_db  # 从 core.db 导入数据库初始化函数
from core.db import save_job  # 从 core.db 导入岗位保存函数


COOKIE_PATH = PROJECT_ROOT / "data" / "cookies" / "boss_cookies.json"  # 拼出 BOSS Cookie 文件的完整路径
DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 拼出 SQLite 数据库文件路径


def parse_args() -> argparse.Namespace:  # 定义函数：解析命令行参数
    parser = argparse.ArgumentParser(description="CareerPilot BOSS 岗位采集脚本")  # 创建命令行参数解析器

    parser.add_argument("--keyword", required=True, help="搜索关键词，例如：数据分析")  # 添加必填参数：搜索关键词

    parser.add_argument("--city", default="深圳", help="搜索城市，例如：深圳、北京、南京")  # 添加参数：城市名，默认深圳

    parser.add_argument("--city-code", default="", help="BOSS 城市代码；如果传了这个参数，会优先使用它")  # 添加参数：城市代码，优先级高于城市名

    parser.add_argument("--limit", type=int, default=3, help="采集岗位数量，默认 3")  # 添加参数：采集数量，默认 3

    return parser.parse_args()  # 返回解析后的参数对象


def main() -> None:  # 定义主函数，负责执行命令行采集
    args = parse_args()  # 读取命令行参数

    city_code = args.city_code or get_city_code(args.city)  # 如果传了城市代码就直接用，否则根据城市名自动查询城市代码

    print(f"搜索城市：{args.city}，城市代码：{city_code}")  # 打印实际使用的城市和城市代码

    jobs = crawl_boss_jobs(  # 调用 BOSS 采集函数
        cookie_path=str(COOKIE_PATH),  # 传入 Cookie 文件路径
        keyword=args.keyword,  # 传入搜索关键词
        city_code=city_code, # 传入最终确定的城市代码
        limit=args.limit,  # 传入采集数量
    )  # 结束采集函数调用

    init_db(str(DB_PATH))  # 初始化数据库，确保 jobs 表已经存在

    inserted_count = 0  # 初始化新增岗位计数

    skipped_count = 0  # 初始化重复岗位计数

    for job in jobs:  # 遍历每一个采集到的岗位
        inserted = save_job(str(DB_PATH), job)  # 把当前岗位保存到 SQLite 数据库

        if inserted:  # 如果这条岗位是新插入
            inserted_count += 1  # 新增计数加一
        else:  # 如果这条岗位已经存在
            skipped_count += 1  # 重复计数加一

    print(json.dumps(jobs, ensure_ascii=False, indent=2))  # 把岗位结果用 JSON 格式打印出来，方便检查字段

    print(f"数据库保存完成：新增 {inserted_count} 条，跳过重复 {skipped_count} 条")  # 打印数据库保存结果


if __name__ == "__main__":  # 判断当前文件是不是被直接运行
    main()  # 如果是直接运行，就执行 main 函数