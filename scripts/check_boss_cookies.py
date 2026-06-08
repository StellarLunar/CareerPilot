import sys  # 导入 sys，用来临时修改 Python 的模块搜索路径
from pathlib import Path  # 导入 Path，用来安全地处理文件路径


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取项目根目录，也就是 scripts 文件夹的上一级
sys.path.insert(0, str(PROJECT_ROOT))  # 把项目根目录加入 Python 搜索路径，让它能找到 boss 文件夹


from boss.cookies import load_boss_cookies  # 从 boss.cookies 导入刚才写好的 Cookie 加载函数


COOKIE_PATH = PROJECT_ROOT / "data" / "cookies" / "boss_cookies.json"  # 拼出 BOSS Cookie 文件的完整路径


def main() -> None:  # 定义主函数，负责执行这次检查
    cookies = load_boss_cookies(str(COOKIE_PATH))  # 调用 Cookie 加载函数，读取并校验 Cookie 文件
    print(f"Cookie 加载成功，共 {len(cookies)} 条")  # 打印成功信息和 Cookie 数量


if __name__ == "__main__":  # 判断当前文件是不是被直接运行
    main()  # 如果是直接运行，就执行 main 函数