#数据库测试
import sys  # 导入 sys，用来临时修改 Python 的模块搜索路径
from pathlib import Path  # 导入 Path，用来计算项目根目录


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录，也就是 scripts 文件夹的上一级
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 搜索路径，让脚本能导入 core 模块


from core.db import init_db  # 从 core.db 导入数据库初始化函数


DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 拼出 SQLite 数据库文件路径


def main() -> None:  # 定义主函数，负责初始化数据库
    init_db(str(DB_PATH))  # 调用初始化函数，创建数据库文件和 jobs 表

    print(f"数据库初始化完成: {DB_PATH}")  # 打印数据库初始化完成信息


if __name__ == "__main__":  # 判断当前文件是不是被直接运行
    main()  # 如果是直接运行，就执行 main 函数