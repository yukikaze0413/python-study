"""
Day 3 练习：条件判断与循环（成绩等级评估器 + 猜数字游戏）

任务目标：
1. 实现成绩等级判断函数 evaluate_grade(score) 及循环统计交互 run_grade_evaluator()。
2. 实现猜数字游戏 play_guessing_game(max_attempts=7)，正确处理非法输入与次数限制。
3. 在 main() 中提供主菜单，支持重复游玩或切换功能，直到用户选择退出。

运行方式：
    python exercise.py
"""

import random


def evaluate_grade(score):
    """根据百分制成绩返回等级字符串；成绩超出 [0, 100] 返回 None。

    等级规则：
        90 <= score <= 100 -> "A (优秀)"
        80 <= score < 90   -> "B (良好)"
        70 <= score < 80   -> "C (中等)"
        60 <= score < 70   -> "D (及格)"
        0 <= score < 60    -> "F (不及格)"
        其他               -> None
    """
    # TODO: 使用 if / elif / else 实现边界检查与等级返回
    if 90 <= score <= 100:
        return 'A'
    elif 80 <= score < 90:
        return 'B'
    elif 70 <= score < 80:
        return 'C'
    elif 60 <= score < 70:
        return 'D'
    elif 0 <= score < 60:
        return 'F'
    else:
        return None


def run_grade_evaluator():
    """循环读取多个成绩，逐个输出等级，输入 q 结束并输出统计摘要。"""
    print("\n--- 成绩等级判断程序（输入 q 返回主菜单）---")
    # TODO:
    # 1. 初始化统计变量：valid_count, total_score, pass_count, highest, lowest
    # 2. 使用 while True 循环读取用户输入（strip 后小写若为 "q" 则 break）
    # 3. 尝试转为 float，失败则提示并 continue
    # 4. 调用 evaluate_grade(score)，如果返回 None（超出 0~100），提示并 continue
    # 5. 打印成绩与等级，并更新各项统计值（提示：highest/lowest 初始可设为 None）
    # 6. 循环结束后，若 valid_count > 0，打印有效人数、平均分、最高分、最低分、及格率；
    #    否则提示“未输入任何有效成绩”。
    valid_count = 0
    highest = 0
    lowest = 100
    total_score = 0
    pass_count = 0
    while True:
        usr_input=input().strip()
        if usr_input.lower() == 'q':
            break
        try:
            score = float(usr_input)
        except ValueError:
            print("输入无效，请重新输入")
            continue
        if evaluate_grade(score) != None :
            valid_count= valid_count+1
            if score >= highest:
                highest = score
            if score <= lowest:
                lowest = score
            total_score = total_score + score
            if score >= 60:
                pass_count = pass_count+1
        else:
            print("请输入正确的分数")
            continue
    if valid_count > 0 :
        print(f"有效人数：{valid_count}\n平均分：{total_score/valid_count:.2f}\n最高分：{highest}\n最低分：{lowest}\n及格率：{pass_count/valid_count:.2f}")
    else:
        print("未输入任何有效成绩")
    print("请先完成 run_grade_evaluator() 中的 TODO！")


def play_guessing_game(max_attempts=7):
    """猜数字游戏：系统随机生成 1~100 的整数，玩家在限定次数内猜测。"""
    print(f"\n--- 猜数字游戏（范围 1~100，共 {max_attempts} 次机会，输入 q 放弃）---")
    secret = random.randint(1, 100)
    attempts = 0

    # TODO:
    # 1. 使用 while attempts < max_attempts 循环
    # 2. 提示当前是第 attempts + 1 次猜测，读取用户输入
    # 3. 若输入 "q"（不区分大小写），揭晓答案 secret 并 return
    # 4. 尝试转为 int；若报错提示“请输入整数”并用 continue（不消耗次数！）
    # 5. 若数字不在 1~100 范围内，提示超出范围并用 continue（不消耗次数！）
    # 6. 合法猜测：attempts += 1
    # 7. 比较 guess 与 secret：
    #    - 相等：祝贺猜中并打印用了几次，然后 return 或 break
    #    - 偏大：提示“太大了”
    #    - 偏小：提示“太小了”
    # 8. 如果循环结束仍未猜中，打印失败提示并揭晓 secret
    while attempts< max_attempts :      
        print(f"这是第{attempts+1}次尝试")
        ans =input().strip().lower()
        if ans == 'q':
            print(f"答案是：{secret}")
            return None
        try:
            ans_int = int(ans)
        except ValueError:
            print("请输入整数")
            continue
        if ans_int <= 0 or ans_int >100:
            print("超出范围")
            continue
        elif ans_int < secret:
            print("小了")
            attempts += 1
        elif ans_int > secret:
            print("大了")
            attempts += 1
        else :
            print(f"恭喜猜中，用了{attempts+1}次")
            return None
    print(f"挑战失败，答案是{secret}")
    return None
            
    print(f"（调试提示：secret 已生成，但游戏逻辑待实现）")
    _ = (secret, attempts)  # 实现后删除此行


def main():
    """主菜单循环。"""
    while True:
        print("\n=== Day 3 控制流综合练习 ===")
        print("1. 成绩等级判断程序")
        print("2. 猜数字游戏")
        print("0. 退出")

        choice = input("请选择功能 (0/1/2)：").strip()

        # TODO: 根据 choice 分发到对应函数，输入 "0" 时退出循环，其他输入提示无效
        if choice == "0":
            print("再见！")
            break
        elif choice == "1":
            run_grade_evaluator()
        elif choice == "2":
            play_guessing_game()
        else:
            print("无效选项，请输入 0、1 或 2。")


if __name__ == "__main__":
    main()
