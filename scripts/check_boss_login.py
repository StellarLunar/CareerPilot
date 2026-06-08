#测试脚本 打开浏览器 注入 boss_cookies.json 停住让你肉眼看是否已登录
import sys  # 导入 sys，用来临时修改 Python 的模块搜索路径
from pathlib import Path  # 导入 Path，用来计算项目根目录


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录，也就是 scripts 文件夹的上一级
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 搜索路径，让脚本能导入 boss 模块


from boss.browser import create_browser_page  # 从 boss.browser 导入创建浏览器页面的函数
from boss.cookies import apply_boss_cookies  # 从 boss.cookies 导入 Cookie 注入函数


COOKIE_PATH = PROJECT_ROOT / "data" / "cookies" / "boss_cookies.json"  # 拼出 BOSS Cookie 文件的完整路径


def main() -> None:  # 定义主函数，负责测试 BOSS 登录态
    page = create_browser_page()  # 创建一个 DrissionPage 浏览器页面

    cookies = apply_boss_cookies(page, str(COOKIE_PATH))  # 把本地 Cookie 注入浏览器，并拿到 Cookie 列表

    print(f"Cookie 注入完成，共 {len(cookies)} 条")  # 打印注入成功的 Cookie 数量

    input("请看浏览器里是否已经登录 BOSS，确认后按回车关闭...")  # 暂停程序，方便你肉眼检查登录态

    page.quit()  # 关闭浏览器页面和相关进程


if __name__ == "__main__":  # 判断当前文件是不是被直接运行
    main()  # 如果是直接运行，就执行 main 函数