"""
Day 4 练习：学生成绩管理程序（List / Tuple / Dict / Set 综合练习）

任务目标：
1. 使用“列表嵌套字典”存储学生成绩记录。
2. 实现添加（学号去重、成绩范围校验）、查询（学号/姓名）、删除、列表展示（按成绩排序）。
3. 使用 set 统计去重后的科目列表，使用 tuple/dict 展示最高分与最低分统计。

说明：
    今天先在主循环中完成各分支逻辑；明天（Day 5）我们会专门学习如何把大块代码
    拆分成结构清晰、可复用的函数模块！

运行方式：
    python exercise.py
"""


def main():
    # 预置两条示例数据方便你直接测试查询、删除和统计功能
    students = [
        {"id": "S001", "name": "林晓", "subject": "Python", "score": 92.5},
        {"id": "S002", "name": "陈宇", "subject": "Math", "score": 84.0},
    ]

    # 使用 tuple 保存菜单配置（固定不可变）
    menu_options = (
        "1. 添加学生记录",
        "2. 查看所有学生（按成绩降序）",
        "3. 查询学生记录",
        "4. 删除学生记录",
        "5. 查看班级统计信息",
        "0. 退出程序",
    )

    while True:
        print("\n=== 学生成绩管理系统 (Day 4) ===")
        for item in menu_options:
            print(item)

        choice = input("请选择操作 (0-5)：").strip()

        if choice == "0":
            print("已退出学生成绩管理系统。")
            break

        elif choice == "1":
            # TODO: 实现【添加学生记录】
            # 提示：
            # 1. 读取学号 student_id（strip 后不能为空）
            # 2. 检查 student_id 是否已存在于 students 中（提示：可遍历或用集合判断）
            # 3. 读取姓名 name、科目 subject（不能为空）
            # 4. 读取成绩 score，转为 float 并校验 0 <= score <= 100
            # 5. 构造字典 {"id": ..., "name": ..., "subject": ..., "score": ...} 并 append 到 students
            id = input("请输入学号：").strip()
            while True:
                if id == "":
                    print("学号不能为空，请重新输入。")
                    id = input("请输入学号：").strip()
                else:
                    break
            if not id in [s["id"] for s in students]:
                name = input ("请输入姓名：").strip()
                subject = input("请输入科目：").strip()
                while True:
                    try :
                        score = float(input("请输入成绩（0-100）：").strip())
                        if 0 <= score <= 100:
                            break
                        print("成绩必须在 0 到 100 之间，请重新输入。")
                    except ValueError:
                        print("成绩必须是数字，请重新输入。")
                students.append({"id": id, "name": name, "subject": subject, "score": score})                 
                print(f"已添加学生记录：{students[-1]}")
        elif choice == "2":
            # TODO: 实现【查看所有学生（按成绩降序）】
            # 提示：
            # 1. 若 students 为空，打印提示并 continue
            # 2. 使用 sorted(students, key=lambda s: s["score"], reverse=True) 排序
            #    （如果还不熟悉 lambda，也可以先定义一个小函数 get_score(s): return s["score"]）
            # 3. 用 f-string 对齐打印表头和每名学生的学号、姓名、科目、成绩
            if len(students) == 0:
                print("没有学生信息，请输入")
                continue
            sorted_list = sorted(students,key=lambda s:s["score"],reverse=True)
            for s in sorted_list:
                print(f"学号：{s['id']}，姓名：{s['name']}，科目：{s['subject']}，成绩：{s['score']}")                

        elif choice == "3":
            # TODO: 实现【查询学生记录】
            # 提示：
            # 1. 让用户输入关键词（可以是学号或姓名的一部分）
            # 2. 遍历 students，匹配 s["id"].lower() == kw.lower() 或 kw.lower() in s["name"].lower()
            # 3. 把命中的记录收集到 matches 列表中并展示；若 matches 为空提示未找到
            kw = input("请输入要查询的学号或姓名关键字：").strip()
            matches = []
            for s in students:
                if kw.lower() == s["id"].lower() or kw.lower() in s["name"].lower():
                    matches.append(s)
            if not matches  :
                print("未找到")
            else:
                for s in matches:
                    print(f"学号：{s['id']}，姓名：{s['name']}，科目：{s['subject']}，成绩：{s['score']}")


        elif choice == "4":
            # TODO: 实现【删除学生记录】
            # 提示：
            # 1. 输入要删除的学号 target_id
            # 2. 使用 enumerate(students) 查找匹配项的索引 idx
            # 3. 找到后用 removed = students.pop(idx) 删除并打印被删除的学生信息
            # 4. 注意：不要在 for s in students 直接遍历时删除并继续遍历，找到后应立即 break
            # 5. 如果遍历完没找到，提示“未找到该学号”
            flag = False
            target_id = input("请输入待删除的学号").strip().lower()
            for i,v in enumerate(students):
                if v["id"].lower() == target_id:
                    flag = True
                    removed = students.pop(i)
                    print(f"已删除学生记录：{removed}")
                    break
            if not flag:
                print("未找到该学号")
                
            


        elif choice == "5":
            # TODO: 实现【查看班级统计信息】
            # 提示：
            # 1. 若 students 为空，提示暂无数据并 continue
            # 2. 计算总人数、总分、平均分
            # 3. 找出最高分学生和最低分学生（可遍历比较，也可用 max/min 配合 key）
            # 4. 创建一个空集合 subjects = set()，遍历把每个学生的 s["subject"] 加入集合
            # 5. 打印所有统计结果（包含去重后的科目列表）
            if not students :
                print("暂无数据")
                continue
            students_num=len(students)
            full_score = 0
            max_score = 0
            min_score = 100
            for s in students:
                full_score += s["score"]
                if max_score < s["score"]:
                    max_score = s["score"]
                if min_score > s["score"]:
                    min_score= s["score"]
            avg_score = full_score/students_num
            subject = set(s["subject"] for s in students)
            print(f"总人数：{students_num},总分：{full_score},平均分：{avg_score:.2f},最高分：{max_score},最低分：{min_score},科目列表：{subject}")

        else:
            print("无效选项，请输入 0 到 5 之间的数字。")


if __name__ == "__main__":
    main()
