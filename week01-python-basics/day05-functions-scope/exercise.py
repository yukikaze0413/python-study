"""
Day 5 练习：函数拆分、作用域与模块化重构（学生成绩管理系统 v2）

任务目标：
1. 完成一个简单递归练习 recursive_sum(numbers)。
2. 将 Day 4 的学生成绩管理程序重构为“数据逻辑层 + 交互展示层”分离的函数结构。
3. 合理使用默认参数、关键字参数、多返回值，避免使用 global 全局变量。
4. 通过内置的 run_logic_tests() 验证数据逻辑层全部通过。

运行方式：
    python exercise.py
"""


# ============================================================
# Part 1: 简单递归热身
# ============================================================

def recursive_sum(numbers):
    """使用递归计算数字列表的总和（不要用内置 sum()）。

    示例:
        recursive_sum([]) -> 0
        recursive_sum([10, 20, 30]) -> 60
    """
    # TODO:
    # 1. 基线条件：如果 not numbers，返回 0
    # 2. 递归步骤：返回 numbers[0] + recursive_sum(numbers[1:])
    if not numbers:
        return 0
    else:
        return numbers[0]+recursive_sum(numbers[1:])


# ============================================================
# Part 2: 数据逻辑层（纯逻辑，不直接调用 input()）
# ============================================================

def find_student_by_id(students, student_id):
    """按学号精确查找学生，找到返回学生字典，未找到返回 None。"""
    # TODO: 遍历 students，匹配学号（建议忽略首尾空格，可选择忽略大小写）
    for s in students:
        if s["id"].lower() == student_id.strip().lower():
            return s  


def add_student(students, student_id, name, subject, score):
    """校验并添加一名学生到 students 列表。

    返回:
        (bool, str): (是否成功, 提示信息)
        例如 (True, "添加成功") 或 (False, "学号 S001 已存在")
    """
    # TODO:
    # 1. 清洗 student_id / name / subject（strip），任一为空则返回 (False, 原因)
    # 2. 调用 find_student_by_id 检查学号是否重复，重复则返回 (False, 原因)
    # 3. 校验 score 在 0 <= score <= 100 范围内，不合法返回 (False, 原因)
    # 4. 构造字典并 append 到 students，返回 (True, "添加成功")
    clean_id = student_id.strip()
    clean_name = name.strip()
    clean_subject = subject.strip()
    if not clean_id or not clean_name or not clean_subject:
        return False, "学号、姓名、科目均不能为空"
    if find_student_by_id(students, clean_id):
        return False, f"学号 {clean_id} 已存在"
    if not (0 <= score <= 100):
        return False, "成绩不合法，需在 0~100 之间"
    students.append({"id": clean_id, "name": clean_name, "subject": clean_subject, "score": score})
    return True, "添加成功"


def search_students(students, keyword):
    """按学号或姓名包含关键词搜索学生（不区分大小写），返回匹配的学生列表。"""
    # TODO: 清洗 keyword；若为空直接返回空列表 []；否则收集所有匹配项返回
    clean_key = keyword.strip().lower()
    target = []
    if not clean_key:
        return []
    else:
        for s in students:
            if clean_key in s["id"].lower() or clean_key in s["name"].lower():
                target.append(s)
        return target


def delete_student(students, student_id):
    """按学号删除学生。找到并删除后返回被删除的学生字典；未找到返回 None。"""
    # TODO: 使用 enumerate(students) 查找对应学号并用 pop() 删除返回
    clean_id = student_id.strip().lower()
    for i,s in enumerate(students):
        if s["id"].lower() == clean_id:
            return students.pop(i)
    return None

def calculate_stats(students):
    """计算班级统计信息。若 students 为空返回 None。

    返回字典结构:
        {
            "count": 总人数,
            "average": 平均分,
            "highest": 最高分学生字典,
            "lowest": 最低分学生字典,
            "subjects": 去重后的科目集合 (set),
        }
    """
    # TODO: 实现统计逻辑，注意空列表返回 None
    if not students:
        return None
    score = []
    subject=set()
    count = len(students)
    for s in students:
        score.append(s["score"])
        subject.add(s["subject"])
    full_score = recursive_sum(score)
    avg = full_score/count
    return {"count" : count,
            "average" : avg,
            "highest" : max(students,key = lambda s:s["score"]),
            "lowest" : min(students,key = lambda s:s["score"]),
            "subjects" : subject,
            }
        

# ============================================================
# Part 3: 命令行交互与展示层
# ============================================================

def print_students(students, sort_by_score=True):
    """格式化打印学生列表；默认按成绩降序排列。"""
    if not students:
        print("暂无学生记录。")
        return

    # TODO:
    # 1. 如果 sort_by_score 为 True，使用 sorted() 按成绩降序排序（不要破坏原列表顺序！）
    # 2. 使用 f-string 对齐打印表头与每一条学生记录
    if sort_by_score:
        sorted_list = sorted(students, key= lambda s:s["score"],reverse=True)
        for s in sorted_list:
            print(f"{'='*60}\n"
                  f"学号：{s['id']}，姓名：{s['name']}，科目：{s['subject']}，成绩：{s['score']}\n"
                  f"{'='*60}\n")
    else:
        for s in students:
            print(f"{'='*60}\n"
                              f"学号：{s['id']}，姓名：{s['name']}，科目：{s['subject']}，成绩：{s['score']}\n"
                              f"{'='*60}\n")
        

def prompt_score(prompt="请输入成绩 (0~100)："):
    """辅助交互函数：循环读取合法的浮点成绩。"""
    # TODO: 循环读取输入，转为 float 并校验范围 0~100，合法则返回 float
    while True:
        try:
            score = float(input(prompt))
            if 0 <= score <= 100 :
                return score
            else:
                print("请输入合法成绩")
                continue
        except ValueError:
            print("请输入合法成绩")
            continue


def handle_add(students):
    """交互式添加学生。"""
    # TODO: 读取学号、姓名、科目、成绩，调用 add_student() 并打印返回的提示信息
    while True:
        add_id = input("请输入学号")
        add_name = input ("请输入姓名")
        add_subject = input("请输入科目")
        add_score = prompt_score()
        flag,info = add_student(students,add_id, add_name, add_subject, add_score)
        if flag:
            print(info)
            break
        else:
            print(info)
            continue 


def handle_search(students):
    """交互式搜索学生。"""
    # TODO: 读取关键词，调用 search_students()，再调用 print_students() 展示结果
    kw = input("请输入关键词")
    print(f"已找到：{search_students(students,kw)}")


def handle_delete(students):
    """交互式删除学生。"""
    # TODO: 读取学号，调用 delete_student()，根据返回值打印成功或未找到提示
    del_id = input("请输入学号")
    if not delete_student(students,del_id):
        print("未找到对象")
    else:
        print("删除成功")


def handle_stats(students):
    """交互式展示统计信息。"""
    # TODO: 调用 calculate_stats(students)，若为 None 提示暂无数据，否则美观打印各项指标
    stats = calculate_stats(students)
    if not stats:
        print("暂无数据")
        return
    print(f"总人数：{stats['count']}")
    print(f"平均分：{stats['average']:.2f}")
    print(f"最高分：{stats['highest']['name']} ({stats['highest']['score']})")
    print(f"最低分：{stats['lowest']['name']} ({stats['lowest']['score']})")
    print(f"涉及科目：{', '.join(stats['subjects'])}")


def run_logic_tests():
    """自动化测试数据逻辑层（完成 Part 1 和 Part 2 后取消注释调用即可验证）。"""
    assert recursive_sum([]) == 0
    assert recursive_sum([10, 20, 30]) == 60

    demo = []
    ok, _ = add_student(demo, "S001", "Alice", "Python", 95)
    assert ok is True
    ok_dup, _ = add_student(demo, "S001", "Bob", "Math", 80)
    assert ok_dup is False
    ok_bad, _ = add_student(demo, "S002", "Bob", "Math", 120)
    assert ok_bad is False
    add_student(demo, "S002", "Bob", "Math", 80)

    assert len(search_students(demo, "ali")) == 1
    stats = calculate_stats(demo)
    assert stats["count"] == 2
    assert stats["average"] == 87.5
    assert stats["subjects"] == {"Python", "Math"}

    removed = delete_student(demo, "S001")
    assert removed is not None and removed["name"] == "Alice"
    assert delete_student(demo, "S999") is None
    print("所有数据逻辑断言测试通过！")


def main():
    # TODO: 完成 Part 1 和 Part 2 后，取消下一行注释验证所有核心函数！
    run_logic_tests()

    students = [
        {"id": "S001", "name": "林晓", "subject": "Python", "score": 92.5},
        {"id": "S002", "name": "陈宇", "subject": "Math", "score": 84.0},
    ]

    while True:
        print("\n=== 学生成绩管理系统 v2（函数模块化版）===")
        print("1. 添加学生")
        print("2. 查看所有学生（按成绩降序）")
        print("3. 查看所有学生（按录入顺序）")
        print("4. 查询学生")
        print("5. 删除学生")
        print("6. 班级统计")
        print("0. 退出")

        choice = input("请选择操作 (0-6)：").strip()

        if choice == "0":
            print("再见！")
            break
        elif choice == "1":
            handle_add(students)
        elif choice == "2":
            print_students(students, sort_by_score=True)
        elif choice == "3":
            print_students(students, sort_by_score=False)
        elif choice == "4":
            handle_search(students)
        elif choice == "5":
            handle_delete(students)
        elif choice == "6":
            handle_stats(students)
        else:
            print("无效选项，请重新输入。")


if __name__ == "__main__":
    main()
