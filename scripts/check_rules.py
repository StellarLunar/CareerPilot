import sys  # 导入 sys，用来临时修改 Python 的模块搜索路径
from pathlib import Path  # 导入 Path，用来计算项目根目录


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录，也就是 scripts 文件夹的上一级
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 搜索路径，让脚本能导入 core 模块


from core.rules import default_filter_config  # 从 core.rules 导入默认过滤配置函数
from core.rules import filter_job  # 从 core.rules 导入岗位过滤函数


def main() -> None:  # 定义主函数，负责测试岗位过滤规则
    config = default_filter_config()  # 创建默认过滤配置

    good_job = {  # 准备一条应该通过的岗位
        "title": "数据分析师",  # 设置岗位标题
        "city": "深圳",  # 设置城市
        "salary": "15-25K",  # 设置薪资
        "education": "本科",  # 设置学历
        "experience": "1-3年",  # 设置经验
        "description": "负责数据分析、指标体系、业务增长分析。",  # 设置岗位描述
    }  # 通过岗位数据结束

    bad_job = {  # 准备一条应该被拒绝的岗位
        "title": "电话销售",  # 设置岗位标题
        "city": "北京",  # 设置城市
        "salary": "5-8K",  # 设置薪资
        "education": "高中",  # 设置学历
        "experience": "5-10年",  # 设置经验
        "description": "负责电话邀约客户，完成销售转化。",  # 设置岗位描述
    }  # 拒绝岗位数据结束

    good_result = filter_job(good_job, config)  # 过滤通过岗位

    bad_result = filter_job(bad_job, config)  # 过滤拒绝岗位

    print(good_result)  # 打印通过岗位的过滤结果

    print(bad_result)  # 打印拒绝岗位的过滤结果


if __name__ == "__main__":  # 判断当前文件是不是被直接运行
    main()  # 如果是直接运行，就执行 main 函数