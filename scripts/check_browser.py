#测试脚本，只验证浏览器能不能打开

import sys  # 导入 sys，用来临时修改 Python 的模块搜索路径
from pathlib import Path  # 导入 Path，用来计算项目根目录


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录，也就是 scripts 文件夹的上一级
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 搜索路径，让脚本能导入 boss 模块


from boss.browser import create_browser_page  # 从 boss.browser 导入创建浏览器页面的函数


def main() -> None:  # 定义主函数，负责执行浏览器测试
    page = create_browser_page()  # 创建一个 DrissionPage 浏览器页面
    page.get("https://www.zhipin.com/")  # 打开 BOSS 直聘首页
    print("浏览器打开成功")  # 如果上一步没有报错，就打印成功信息
    input("按回车关闭浏览器...")  # 暂停程序，方便你观察浏览器是否真的打开
    page.quit()  # 关闭浏览器页面和相关进程


if __name__ == "__main__":  # 判断当前文件是不是被直接运行
    main()  # 如果是直接运行，就执行 main 函数