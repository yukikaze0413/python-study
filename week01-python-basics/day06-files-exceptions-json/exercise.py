"""
Day 6 练习：支持 JSON 数据持久化的学生信息管理程序

任务目标：
1. 使用 pathlib.Path 定位同目录的 JSON 文件，避免工作目录变化导致路径错误。
2. 实现 load_students / save_students，完善 FileNotFoundError、JSONDecodeError、OSError 等异常处理。
3. 实现增、查、改成绩、删以及从 sample_students.json 导入示例数据，每次数据变更自动持久化。
4. 亲自测试文件缺失、JSON 损坏、非法顶层类型等异常场景。

运行方式：
    python exercise.py
"""

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "students.json"
SAMPLE_FILE = BASE_DIR / "sample_students.json"


# ============================================================
# 1. 文件持久化层（JSON 读写 + 异常处理）
# ============================================================

def load_students(file_path):
    """从 JSON 文件加载学生列表；遇到文件缺失或格式错误时优雅降级返回 []。"""
    # TODO:
    # 1. 使用 try / except / else / finally
    # 2. 在 try 中用 with open(file_path, "r", encoding="utf-8") as f: 读取 json.load(f)
    # 3. 校验加载的数据是否是 list（isinstance(data, list)），不是则打印警告并返回 []
    # 4. 分别捕获：
    #    - FileNotFoundError: 友好提示首次运行将创建新数据文件，返回 []
    #    - json.JSONDecodeError as e: 打印报错位置/原因，返回 []
    #    - OSError as e: 打印读取失败原因，返回 []
    # 5. 在 else 中打印“已加载 N 条学生记录”并返回 data
    print(f"TODO: 请实现 load_students({file_path})")
    return []


def save_students(file_path, students):
    """将学生列表以 UTF-8、可读缩进格式保存到 JSON 文件。成功返回 True，失败返回 False。"""
    # TODO:
    # 1. 使用 try / except / finally
    # 2. 用 with open(file_path, "w", encoding="utf-8") as f:
    #    json.dump(students, f, ensure_ascii=False, indent=2)
    # 3. 捕获 (OSError, TypeError) as e，打印错误并返回 False
    # 4. 正常写入后返回 True
    # 5. 在 finally 中打印一条简短的状态日志（体会 finally 的执行时机）
    print(f"TODO: 请实现 save_students({file_path}, ...)")
    return False


# ============================================================
# 2. 业务逻辑层
# ============================================================

def find_student(students, student_id):
    """按学号查找学生字典，不存在返回 None。"""
    # TODO: 忽略大小写匹配 student_id
    pass


def add_student(students, student_id, name, subject, score):
    """添加学生记录，返回 (bool, str)。"""
    # TODO: 校验字段非空、学号不重复、0 <= score <= 100，合法则追加到 students
    pass


def update_student_score(students, student_id, new_score):
    """修改指定学号学生的成绩，返回 (bool, str)。"""
    # TODO:
    # 1. 校验 0 <= new_score <= 100
    # 2. 调用 find_student 查找，不存在返回 (False, "未找到该学号")
    # 3. 更新 student["score"] = new_score 并返回 (True, "成绩已更新")
    pass


def delete_student(students, student_id):
    """按学号删除学生，返回被删除的字典或 None。"""
    # TODO: 查找并 pop 删除
    pass


def import_sample_data(students, sample_path):
    """从 sample_students.json 导入示例数据（自动跳过已存在的学号），返回成功导入条数。"""
    # TODO:
    # 1. 调用 load_students(sample_path) 读取示例列表
    # 2. 遍历示例列表，对每条记录若学号尚不存在，则调用 add_student 添加并计数
    # 3. 返回新增导入的数量
    pass


# ============================================================
# 3. 交互层
# ============================================================

def print_students(students):
    """格式化打印所有学生记录。"""
    if not students:
        print("当前没有任何学生记录。")
        return
    # TODO: 按成绩降序格式化打印学号、姓名、科目、成绩
    for s in students:
        print(s)


def read_valid_score(prompt="请输入成绩 (0~100)："):
    """循环读取一个 0~100 的合法浮点数成绩。"""
    # TODO: 用 try / except ValueError 处理非数字输入，并校验 0 <= score <= 100
    pass


def main():
    print(f"数据文件路径：{DATA_FILE}")
    students = load_students(DATA_FILE)

    while True:
        print("\n=== JSON 学生信息管理系统 (Day 6) ===")
        print("1. 查看所有学生")
        print("2. 添加学生（自动保存）")
        print("3. 修改学生成绩（自动保存）")
        print("4. 查询学生")
        print("5. 删除学生（自动保存）")
        print("6. 导入示例数据（sample_students.json）")
        print("0. 保存并退出")

        choice = input("请选择操作 (0-6)：").strip()

        if choice == "0":
            save_students(DATA_FILE, students)
            print("数据已保存，再见！")
            break
        elif choice == "1":
            print_students(students)
        elif choice == "2":
            # TODO: 读取输入 -> 调用 add_student -> 若成功则立即 save_students(DATA_FILE, students)
            print("TODO: 请完成添加学生交互分支")
        elif choice == "3":
            # TODO: 读取学号与新成绩 -> 调用 update_student_score -> 若成功则立即 save_students
            print("TODO: 请完成修改成绩交互分支")
        elif choice == "4":
            # TODO: 读取学号或姓名关键词并展示匹配记录
            print("TODO: 请完成查询学生交互分支")
        elif choice == "5":
            # TODO: 读取学号 -> 调用 delete_student -> 若成功则立即 save_students
            print("TODO: 请完成删除学生交互分支")
        elif choice == "6":
            # TODO: 调用 import_sample_data(students, SAMPLE_FILE) -> 若导入条数 > 0 则 save_students
            print("TODO: 请完成导入示例数据交互分支")
        else:
            print("无效选项，请输入 0 到 6。")


if __name__ == "__main__":
    main()
