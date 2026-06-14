import argparse  # 导入 argparse，用来读取统一命令
import subprocess  # 导入 subprocess，用来调用现有脚本
import sys  # 导入 sys，用来获取当前 Conda 环境的 Python
from pathlib import Path  # 导入 Path，用来处理项目路径


PROJECT_ROOT = Path(__file__).resolve().parent  # 获取 CareerPilot 项目根目录

COMMAND_SCRIPTS = {  # 定义统一命令和现有脚本的对应关系
    "crawl": "scripts/crawl_boss.py",  # 执行 BOSS 岗位采集
    "filter": "scripts/filter_jobs.py",  # 执行岗位自动过滤
    "list-liked": "scripts/list_liked_jobs.py",  # 查看人工标记的想投岗位
    "applications": "scripts/list_applications.py",  # 查看岗位投递进度
    "export": "scripts/export_passed_jobs.py",  # 导出通过或想投岗位
    "export-applications": "scripts/export_applications.py",  # 导出投递记录
        "mark-job": "scripts/mark_job.py",  # 修改岗位的人工筛选状态
    "manage-application": "scripts/manage_application.py",  # 修改岗位投递状态、时间和备注
}  # 命令对应关系定义结束


def parse_args() -> argparse.Namespace:  # 定义统一命令参数解析函数
    parser = argparse.ArgumentParser(description="CareerPilot 统一命令入口")  # 创建参数解析器

    parser.add_argument(  # 添加功能命令参数
        "command",  # 定义命令参数名称
        choices=sorted(COMMAND_SCRIPTS),  # 限制为已经支持的命令
        help="需要执行的功能命令",  # 添加参数帮助说明
    )  # 功能命令参数定义结束

    parser.add_argument(  # 添加需要转发给原脚本的参数
        "arguments",  # 定义转发参数名称
        nargs=argparse.REMAINDER,  # 接收命令后面的全部剩余参数
        help="转发给对应脚本的参数",  # 添加参数帮助说明
    )  # 转发参数定义结束

    return parser.parse_args()  # 返回解析后的命令参数


def main() -> None:  # 定义程序主函数
    args = parse_args()  # 读取统一命令和转发参数
    script_path = PROJECT_ROOT / COMMAND_SCRIPTS[args.command]  # 获取需要运行的脚本路径

    if not script_path.exists():  # 判断目标脚本是否存在
        print(f"脚本不存在：{script_path}")  # 打印脚本不存在提示
        raise SystemExit(1)  # 使用错误状态码结束程序

    command = [sys.executable, str(script_path), *args.arguments]  # 使用当前 Conda 环境构建脚本命令

    result = subprocess.run(command, cwd=str(PROJECT_ROOT), check=False)  # 在项目根目录运行目标脚本

    raise SystemExit(result.returncode)  # 返回目标脚本的执行状态码


if __name__ == "__main__":  # 判断当前文件是否被直接运行
    main()  # 执行程序主函数