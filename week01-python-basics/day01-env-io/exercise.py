"""
Day 1 练习：命令行简单计算器（带输入校验）

任务目标：
1. 实现输入数字并校验（非法数字时友好提示并重新输入）。
2. 实现输入运算符并校验（仅允许 +、-、*、/）。
3. 实现加减乘除计算，并正确处理除数为 0 的情况。
4. 在 main() 中串联整个交互流程，输出清晰的计算结果。

运行方式：
    python exercise.py
"""


def get_number(prompt):
    """提示用户输入一个合法的数字（整数或小数），返回 float 类型。"""
    # TODO: 使用循环读取 input(prompt)
    # 提示：
    # 1. 用 .strip() 去掉用户输入前后的空格
    # 2. 用 try ... except ValueError 尝试 float(...) 转换
    # 3. 转换成功就 return 该数字；失败就打印错误提示继续循环
    while True:
        str_input = input(prompt).strip()
        try:
            num = float(str_input)
            return num
        except ValueError:
            print("输入无效，请输入合法数字")
         


def get_operator():
    """提示用户输入运算符（+、-、*、/），校验合法后返回该运算符字符串。"""
    # TODO: 使用循环读取用户输入的运算符
    # 提示：
    # 1. 合法运算符集合为 ("+", "-", "*", "/")
    # 2. 去掉首尾空格后判断是否在合法运算符中
    # 3. 合法则返回，不合法则打印提示并重新输入
    while True:
        valid_str = ("+","-","*","/")
        str_input = input().strip()
        if str_input in valid_str:
            return str_input
        else :
            print("请输入正确运算符")

def calculate(num1, operator, num2):
    """根据运算符计算两个数字的结果。

    参数:
        num1 (float): 第一个数字
        operator (str): 运算符，"+", "-", "*", "/" 之一
        num2 (float): 第二个数字

    返回:
        float 或 None: 计算成功返回结果；如果除数为 0，打印提示并返回 None
    """
    # TODO: 使用 if / elif / else 实现加减乘除
    # 提示：当 operator == "/" 时，先判断 num2 == 0，避免 ZeroDivisionError
    if operator == "+":
        return num1+num2
    elif operator == "-":
        return num1-num2
    elif operator == "*":
        return num1*num2
    else:
        if num2 == 0:
            print("除数不能为0")
        else:
            return num1/num2 

def main():
    """简单计算器主入口。"""
    print("=== 简单命令行计算器 ===")
    print("支持运算符：+  -  *  /")

    # TODO:
    # 1. 调用 get_number("请输入第一个数字：") 获取 num1
    # 2. 调用 get_operator() 获取 operator
    # 3. 调用 get_number("请输入第二个数字：") 获取 num2
    # 4. 调用 calculate(num1, operator, num2) 获取 result
    # 5. 如果 result 不是 None，打印类似 "10.0 + 5.0 = 15.0" 的结果
    # 6. （进阶）用 while 循环询问用户 "是否继续计算？(y/n): "，输入 n 时退出程序
    is_running = True
    while is_running:
        num1=get_number("请输入第一个数字：")
        print("请输入运算符")
        operator=get_operator()
        num2=get_number("请输入第二个数字：")
        result=calculate(num1, operator, num2)
        if result is not None:
            print(num1,operator,num2,"=",result)
        while True:
            choice= input("是否继续计算?(y/n)").strip().lower()
            if choice == "n":
                is_running=False
                break
            elif choice == "y":
                break
            else:
                print("输入无效请重试")
    print("感谢使用，再见")
if __name__ == "__main__":
    main()
