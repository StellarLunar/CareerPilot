#数据库增加字段--投递状态字段和投递记录时间，以及岗位备注
import sqlite3  # 导入 sqlite3，用来操作 SQLite 数据库
from pathlib import Path  # 导入 Path，用来处理文件路径


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # 获取 CareerPilot 项目根目录
DB_PATH = PROJECT_ROOT / "data" / "career_pilot.db"  # 定义数据库文件路径


def get_column_names(cursor: sqlite3.Cursor) -> set[str]:  # 定义函数，用来获取 jobs 表的全部字段名
    cursor.execute("PRAGMA table_info(jobs)")  # 查询 jobs 表的结构信息
    columns = cursor.fetchall()  # 获取字段结构查询结果
    return {column[1] for column in columns}  # 返回字段名集合


def main() -> None:  # 定义数据库迁移主函数
    if not DB_PATH.exists():  # 判断数据库文件是否存在
        print(f"数据库不存在：{DB_PATH}")  # 打印数据库不存在提示
        return  # 结束当前程序

    conn = sqlite3.connect(str(DB_PATH))  # 连接 CareerPilot 数据库

    try:  # 开始执行数据库迁移
        cursor = conn.cursor()  # 创建数据库游标
        column_names = get_column_names(cursor)  # 获取 jobs 表当前已有的字段
        added_columns = []  # 创建列表，用来记录本次新增的字段

        if "application_status" not in column_names:  # 判断投递状态字段是否不存在
            cursor.execute("ALTER TABLE jobs ADD COLUMN application_status TEXT DEFAULT 'not_applied'")  # 添加投递状态字段
            added_columns.append("application_status")  # 记录新增的投递状态字段

        if "applied_at" not in column_names:  # 判断投递时间字段是否不存在
            cursor.execute("ALTER TABLE jobs ADD COLUMN applied_at TEXT")  # 添加投递时间字段
            added_columns.append("applied_at")  # 记录新增的投递时间字段

        if "notes" not in column_names:  # 判断岗位备注字段是否不存在
            cursor.execute("ALTER TABLE jobs ADD COLUMN notes TEXT")  # 添加岗位备注字段
            added_columns.append("notes")  # 记录新增的岗位备注字段

        conn.commit()  # 提交数据库结构修改

        if added_columns:  # 判断本次是否新增了字段
            print(f"迁移完成，新增字段：{', '.join(added_columns)}")  # 打印新增字段列表
        else:  # 如果三个字段原本都已经存在
            print("三个投递管理字段均已存在，无需迁移")  # 打印无需迁移提示

    except sqlite3.Error as error:  # 捕获 SQLite 数据库异常
        conn.rollback()  # 回滚本次未完成的数据库修改
        print(f"数据库迁移失败：{error}")  # 打印迁移失败原因
        raise  # 继续抛出异常，保留完整错误信息

    finally:  # 无论迁移成功还是失败都会执行
        conn.close()  # 关闭数据库连接


if __name__ == "__main__":  # 判断当前脚本是否被直接运行
    main()  # 执行数据库迁移主函数