#测试数据库插入脚本
import sys  # 导入 sys，用来临时修改 Python 的模块搜索路径
from pathlib import Path  # 导入 Path，用来计算项目根目录


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录，也就是 scripts 文件夹的上一级
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 搜索路径，让脚本能导入 core 模块


from core.db import init_db  # 从 core.db 导入数据库初始化函数
from core.db import save_job  # 从 core.db 导入岗位保存函数


DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 拼出 SQLite 数据库文件路径


def main() -> None:  # 定义主函数，负责测试数据库保存
    init_db(str(DB_PATH))  # 先初始化数据库，确保 jobs 表存在

    job = {  # 准备一条测试岗位数据
        "source": "boss",  # 设置数据来源
        "source_job_id": "test-job-001",  # 设置测试岗位唯一 ID
        "title": "测试岗位",  # 设置岗位标题
        "company": "测试公司",  # 设置公司名称
        "salary": "10-15K",  # 设置薪资
        "city": "深圳",  # 设置城市
        "experience": "经验不限",  # 设置经验要求
        "education": "本科",  # 设置学历要求
        "company_size": "20-99人",  # 设置公司规模
        "industry": "互联网",  # 设置行业
        "description": "这是一条测试数据",  # 设置岗位描述
        "job_url": "https://example.com/test-job-001",  # 设置岗位链接
    }  # 测试岗位数据结束

    inserted = save_job(str(DB_PATH), job)  # 调用保存函数，把测试岗位写入数据库

    print(f"保存完成，是否新插入: {inserted}")  # 打印保存结果


if __name__ == "__main__":  # 判断当前文件是不是被直接运行
    main()  # 如果是直接运行，就执行 main 函数