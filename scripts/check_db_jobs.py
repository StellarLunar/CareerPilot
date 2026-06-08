#查询数据测试
import sys  # 导入 sys，用来临时修改 Python 的模块搜索路径
from pathlib import Path  # 导入 Path，用来计算项目根目录


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录，也就是 scripts 文件夹的上一级
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 搜索路径，让脚本能导入 core 模块


from core.db import list_jobs  # 从 core.db 导入岗位列表查询函数


DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 拼出 SQLite 数据库文件路径


def main() -> None:  # 定义主函数，负责读取最近入库岗位
    jobs = list_jobs(str(DB_PATH), limit=10)  # 查询最近 10 条岗位

    for job in jobs:  # 遍历每一条岗位
        print(job)  # 打印岗位字典


if __name__ == "__main__":  # 判断当前文件是不是被直接运行
    main()  # 如果是直接运行，就执行 main 函数