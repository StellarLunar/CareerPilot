import sys  # 导入 sys，用来修改 Python 模块搜索路径
from pathlib import Path  # 导入 Path，用来计算项目根目录


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取 CareerPilot 项目根目录
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 模块搜索路径

from core.rules import FilterConfig, filter_job  # 导入过滤配置和岗位过滤函数


def create_job(salary: str) -> dict:  # 定义测试岗位生成函数
    return {  # 返回测试岗位数据
        "title": "数据分析师",  # 设置岗位名称
        "city": "深圳",  # 设置工作城市
        "salary": salary,  # 使用传入的薪资
        "education": "本科",  # 设置学历要求
        "experience": "1-3年",  # 设置经验要求
        "description": "负责业务数据分析",  # 设置岗位描述
    }  # 测试岗位数据结束


def main() -> None:  # 定义测试主函数
    config = FilterConfig(  # 创建最低薪资为 10K 的测试配置
        allowed_cities=["深圳"],  # 只允许深圳岗位
        min_salary_k=10,  # 要求最低月薪至少为 10K
        blocked_title_words=[],  # 不设置标题否决词
        blocked_description_words=[],  # 不设置描述否决词
        blocked_educations=[],  # 不设置学历否决项
        blocked_experiences=[],  # 不设置经验否决项
    )  # 测试配置结束

    low_salary_result = filter_job(create_job("7-12K·13薪"), config)  # 测试最低月薪不足的岗位
    valid_salary_result = filter_job(create_job("10-15K"), config)  # 测试最低月薪达标的岗位

    assert low_salary_result.passed is False, "7-12K 的最低月薪不足 10K，应该被拒绝"  # 验证低薪岗位被拒绝
    assert valid_salary_result.passed is True, "10-15K 的最低月薪达到 10K，应该通过"  # 验证达标岗位通过

    print("最低月薪过滤测试通过")  # 所有断言成功后打印提示


if __name__ == "__main__":  # 判断脚本是否被直接运行
    main()  # 执行测试主函数