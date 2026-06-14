import sys  # 导入 sys，用来临时修改 Python 的模块搜索路径
from pathlib import Path  # 导入 Path，用来计算项目根目录


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录，也就是 scripts 文件夹的上一级
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 搜索路径，让脚本能导入 boss 模块


from boss.cities import get_city_code  # 从 boss.cities 导入城市代码获取函数


def main() -> None:  # 定义主函数，负责测试城市代码解析
    city_names = ["深圳", "北京", "南京"]  # 准备几个测试城市名

    for city_name in city_names:  # 遍历每一个城市名
        city_code = get_city_code(city_name)  # 调用函数获取城市代码

        print(f"{city_name}: {city_code}")  # 打印城市名和对应城市代码


if __name__ == "__main__":  # 判断当前文件是不是被直接运行
    main()  # 如果是直接运行，就执行 main 函数