#读取 pending 岗位
#应用过滤规则
#写回 filter_status / filter_reasons
#打印通过和拒绝数量

import json  # 导入 json，用来把过滤原因列表保存成 JSON 字符串
import sys  # 导入 sys，用来临时修改 Python 的模块搜索路径
from pathlib import Path  # 导入 Path，用来计算项目根目录


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录，也就是 scripts 文件夹的上一级
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 搜索路径，让脚本能导入项目模块


from core.db import list_pending_jobs  # 从 core.db 导入读取待过滤岗位函数
from core.db import update_filter_result  # 从 core.db 导入更新过滤结果函数
from core.rules import load_filter_config  # 从 core.rules 导入从 JSON 加载过滤配置的函数
from core.rules import filter_job  # 从 core.rules 导入岗位过滤函数


DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 拼出 SQLite 数据库文件路径
CONFIG_PATH = PROJECT_ROOT / "config" / "filter_rules.json"  # 拼出过滤规则配置文件路径


def main() -> None:  # 定义主函数，负责批量过滤岗位
    config = load_filter_config(str(CONFIG_PATH))  # 从 JSON 配置文件加载过滤规则

    jobs = list_pending_jobs(str(DB_PATH), limit=500)  # 从数据库读取最多 500 条待过滤岗位

    passed_count = 0  # 初始化通过数量

    rejected_count = 0  # 初始化拒绝数量

    for job in jobs:  # 遍历每一个待过滤岗位
        result = filter_job(job, config)  # 调用过滤函数，获取过滤结果

        status = "passed" if result.passed else "rejected"  # 根据过滤结果决定状态

        reasons_json = json.dumps(result.reasons, ensure_ascii=False)  # 把拒绝原因列表转成 JSON 字符串

        update_filter_result(str(DB_PATH), job["id"], status, reasons_json)  # 把过滤结果写回数据库

        if result.passed:  # 如果岗位通过过滤
            passed_count += 1  # 通过数量加一
        else:  # 如果岗位被拒绝
            rejected_count += 1  # 拒绝数量加一

    print(f"过滤完成：通过 {passed_count} 条，拒绝 {rejected_count} 条")  # 打印过滤统计


if __name__ == "__main__":  # 判断当前文件是不是被直接运行
    main()  # 如果是直接运行，就执行主函数