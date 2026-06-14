#同时管理投递状态、首次投递时间和备注
import argparse  # 导入 argparse，用来读取命令行参数
import sqlite3  # 导入 sqlite3，用来操作 SQLite 数据库
from datetime import datetime  # 导入 datetime，用来生成投递时间
from pathlib import Path  # 导入 Path，用来处理项目路径


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取 CareerPilot 项目根目录
DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 定义数据库文件路径

APPLICATION_STATUSES = [  # 定义允许使用的投递状态
    "not_applied",  # 表示尚未投递
    "applied",  # 表示已经投递
    "interviewing",  # 表示正在面试
    "rejected",  # 表示已经被拒绝
    "offered",  # 表示已经收到录用通知
]  # 投递状态定义结束


def parse_args() -> argparse.Namespace:  # 定义命令行参数解析函数
    parser = argparse.ArgumentParser(description="管理岗位投递状态和备注")  # 创建参数解析器
    parser.add_argument("--id", type=int, required=True, help="岗位数据库 ID")  # 添加岗位 ID 参数
    parser.add_argument("--status", choices=APPLICATION_STATUSES, help="新的投递状态")  # 添加投递状态参数
    parser.add_argument("--notes", help="岗位备注内容")  # 添加岗位备注参数
    return parser.parse_args()  # 返回解析后的命令行参数


def main() -> None:  # 定义程序主函数
    args = parse_args()  # 读取命令行参数

    if args.status is None and args.notes is None:  # 判断用户是否没有提供任何修改内容
        print("请至少提供 --status 或 --notes 参数")  # 打印参数缺失提示
        return  # 结束程序

    if not DB_PATH.exists():  # 判断数据库文件是否存在
        print(f"数据库不存在：{DB_PATH}")  # 打印数据库不存在提示
        return  # 结束程序

    conn = sqlite3.connect(str(DB_PATH))  # 连接 SQLite 数据库

    try:  # 开始执行数据库操作
        cursor = conn.cursor()  # 创建数据库游标

        cursor.execute(  # 查询指定岗位当前的信息
            "SELECT title, application_status, applied_at, notes FROM jobs WHERE id = ?",  # 定义查询语句
            (args.id,),  # 传入岗位 ID 参数
        )  # 岗位查询结束

        job = cursor.fetchone()  # 获取查询到的岗位

        if job is None:  # 判断岗位是否不存在
            print(f"没有找到岗位 ID：{args.id}")  # 打印岗位不存在提示
            return  # 结束程序

        title, current_status, current_applied_at, current_notes = job  # 拆分岗位当前信息
        new_status = args.status if args.status is not None else current_status  # 确定更新后的投递状态
        new_notes = args.notes if args.notes is not None else current_notes  # 确定更新后的备注
        new_applied_at = current_applied_at  # 默认保留原来的首次投递时间

        if new_status == "applied" and not current_applied_at:  # 判断是否首次标记为已投递
            new_applied_at = datetime.now().astimezone().isoformat(timespec="seconds")  # 记录本地时区的首次投递时间

        cursor.execute(  # 更新岗位投递信息
            "UPDATE jobs "  # 指定更新 jobs 表
            "SET application_status = ?, applied_at = ?, notes = ? "  # 设置投递状态、投递时间和备注
            "WHERE id = ?",  # 根据岗位 ID 更新指定岗位
            (new_status, new_applied_at, new_notes, args.id),  # 传入需要更新的数据
        )  # 更新语句执行结束

        conn.commit()  # 提交数据库修改

        print(f"岗位：[{args.id}] {title}")  # 打印岗位 ID 和名称
        print(f"投递状态：{new_status}")  # 打印更新后的投递状态
        print(f"首次投递时间：{new_applied_at or '尚未投递'}")  # 打印首次投递时间
        print(f"备注：{new_notes or '无'}")  # 打印岗位备注

    except sqlite3.Error as error:  # 捕获 SQLite 数据库异常
        conn.rollback()  # 回滚未完成的数据库修改
        print(f"更新失败：{error}")  # 打印失败原因
        raise  # 继续抛出异常以显示完整信息

    finally:  # 无论成功还是失败都会执行
        conn.close()  # 关闭数据库连接


if __name__ == "__main__":  # 判断脚本是否被直接运行
    main()  # 执行主函数