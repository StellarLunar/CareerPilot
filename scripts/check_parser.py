#测试从岗位详情链接里提取岗位 ID


import sys  # 导入 sys，用来临时修改 Python 的模块搜索路径
from pathlib import Path  # 导入 Path，用来计算项目根目录


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录，也就是 scripts 文件夹的上一级
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 搜索路径，让脚本能导入 boss 模块


from boss.parser import clean_text  # 从 boss.parser 导入文本清洗函数
from boss.parser import extract_job_id  # 从 boss.parser 导入岗位 ID 提取函数


def main() -> None:  # 定义主函数，负责测试解析工具函数
    job_url = "https://www.zhipin.com/job_detail/abc123.html?lid=test"  # 准备一个模拟的 BOSS 岗位详情链接
    job_id = extract_job_id(job_url)  # 调用函数，从链接中提取岗位 ID
    print(job_id)  # 打印提取结果，期望输出 abc123

    raw_text = "  数据分析师  \n\n  15-25K   本科  "  # 准备一段包含多余空格和空行的测试文本
    cleaned = clean_text(raw_text)  # 调用函数，清洗测试文本
    print(cleaned)  # 打印清洗结果，期望输出两行干净文本


if __name__ == "__main__":  # 判断当前文件是不是被直接运行
    main()  # 如果是直接运行，就执行 main 函数