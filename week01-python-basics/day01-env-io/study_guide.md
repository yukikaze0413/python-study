# Day 1｜11 月 23 日：Python 环境、变量与基本输入输出

## 今日学习目标（当天应掌握）

- 能安装和检查 Python 3.11+ 开发环境，分清解释器交互模式（REPL）与脚本文件执行。
- 能创建并在终端中运行 `.py` 文件。
- 能使用变量保存不同类型的数据，理解 `int`、`float`、`str`、`bool` 及类型转换。
- 能使用 `print()` 与 `input()` 完成基本命令行交互。
- 能独立实现两个数字的加减乘除，并处理用户的非法输入（如非数字、除数为 0、无效运算符）。

---

## 今日时间表

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 检查 Python 3.11 环境；认识 Python 解释器、脚本文件与终端；学习 `print()`、`input()`、变量与赋值 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 2 小时 | 学习整数、浮点数、字符串、布尔值；学习 `type()` 与类型转换；动手完成简单计算器（`exercise.py`） |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 测试计算器各种正常和异常场景；完善输入错误提示（非法数字、除数为 0、不支持的运算符） |
| 14:45–15:15 | 30 分钟 | 总结变量与数据类型到 `notes.md`；使用 Git 初始化或提交今日学习记录 |

---

## 核心知识精讲

### 1. Python 解释器、终端与脚本文件

Python 是一门**解释型语言**：你写的 `.py` 文本文件由 `python` 解释器逐行读取并执行。

在 Windows PowerShell / 终端中检查环境的常用命令：

```powershell
# 查看 Python 版本（推荐 3.11 及以上）
python --version

# 查看当前 python.exe 所在路径
where.exe python

# 运行一个 Python 脚本文件
python exercise.py
```

- **交互式解释器（REPL）**：直接在终端输入 `python` 回车，看到 `>>>` 提示符后可以一行一行试错，输入 `exit()` 退出。适合临时验证语法。
- **脚本文件（`.py`）**：将代码保存为文件（例如 `hello.py`），通过 `python hello.py` 重复运行。正式开发都写脚本文件。

---

### 2. 变量与赋值

可以把变量想象成**贴在数据上的标签**。在 Python 中使用 `=` 进行赋值（不是数学里的“等于”，而是“把右边的值交给左边的名字保存”）：

```python
student_name = "林晓"
age = 21
gpa = 3.85
is_graduated = False

# 变量可以重新赋值，甚至改变指向的数据类型（动态类型）
age = age + 1  # 先计算右边 21 + 1 = 22，再重新绑定给 age
print(student_name, age, gpa, is_graduated)
```

**变量命名规范（PEP 8）**：
- 只能包含字母、数字和下划线 `_`，且**不能以数字开头**（`1st_num` 非法，`num_1` 合法）。
- 区分大小写（`score` 和 `Score` 是两个不同变量）。
- 推荐使用**小写蛇形命名法（snake_case）**，见名知意：`first_number`、`total_price`，不要起 `a`、`b`、`xxx` 这种模糊名字。
- 不能使用 Python 关键字（如 `if`、`for`、`class`、`True`），也尽量避免覆盖内置函数名（如不要把变量命名为 `str`、`list`、`input`）。

---

### 3. 四种最常见的基本数据类型

| 类型名 | 英文 | 示例 | 说明 |
|---|---|---|---|
| 整数 | `int` | `0`, `42`, `-100` | 没有小数点的整数，Python 中整数大小几乎没有上限 |
| 浮点数 | `float` | `3.14`, `-0.5`, `2.0` | 带小数点的数字；注意二进制浮点精度问题（如 `0.1 + 0.2`） |
| 字符串 | `str` | `"hello"`, `'Python'`, `""` | 用单引号或双引号包起来的文本 |
| 布尔值 | `bool` | `True`, `False` | 只有两个值，首字母必须大写，用于条件判断 |

使用 `type()` 可以查看任意数据的类型：

```python
print(type(100))       # <class 'int'>
print(type(100.0))     # <class 'float'>
print(type("100"))     # <class 'str'>
print(type(True))      # <class 'bool'>
```

---

### 4. `print()` 与 `input()`

- `print()` 用于把内容输出到屏幕，可以同时打印多个值，默认用空格分隔、末尾换行：

```python
print("你好", "Python", sep=" - ", end="!\n")
# 输出：你好 - Python!
```

- `input(提示语)` 会暂停程序等待用户输入，按下回车后返回输入内容。

> **最关键的一条规则：`input()` 永远返回字符串（`str`）！** 即使你输入的是 `123`，它拿到的也是 `"123"`，不是整数 `123`。

```python
raw_age = input("请输入你的年龄：")
print("原始类型：", type(raw_age))  # <class 'str'>

# 必须先转换类型才能做数值运算
age = int(raw_age)
print("明年你的年龄是：", age + 1)
```

---

### 5. 类型转换与输入容错

常用类型转换函数：`int()`、`float()`、`str()`、`bool()`。

```python
print(int("42"))       # 42
print(float("3.14"))   # 3.14
print(float("5"))      # 5.0
print(str(100))        # "100"
print(int(3.9))        # 3（注意：直接截断小数部分，不是四舍五入！）
```

如果把无法解析成数字的字符串传给 `float()` 或 `int()`（例如 `float("abc")`），程序会抛出 `ValueError` 并崩溃。为了让程序更健壮，可以先使用简单的 `try / except ValueError` 拦截错误（第 6 天会深入讲解异常机制，今天先会用即可）：

```python
text = input("请输入一个数字：")
try:
    value = float(text)
    print("转换成功：", value)
except ValueError:
    print("输入无效，请输入合法的数字！")
```

---

### 6. Git 仓库初始化速查（14:45–15:15 任务）

如果还没有配置 Git，今天下午结束前确认以下基本操作：

```powershell
# 查看 Git 版本与当前仓库状态
git --version
git status

# 第一次使用 Git 时配置用户名和邮箱
git config --global user.name "你的名字"
git config --global user.email "你的邮箱"

# 将今天完成的改动加入暂存区并提交
git add week01-python-basics/day01-env-io/
git commit -m "feat(week01/day01): complete simple calculator with input validation"
```

---

## 动手练习说明

打开本目录下的 [`exercise.py`](./exercise.py)，按文件中的 `# TODO:` 提示独立完成一个**带输入校验的命令行简单计算器**。

### 功能要求
1. **获取数字输入（`get_number`）**：
   - 提示用户输入一个数字，去除首尾空格（`.strip()`）后转换为 `float`。
   - 如果用户输入了非数字（如 `"abc"`、空字符串 `""`），不要让程序崩溃，而是打印友好提示并让用户重新输入，直到合法为止（或者按提示返回/重试）。
2. **获取运算符（`get_operator`）**：
   - 仅允许用户输入 `+`、`-`、`*`、`/` 四种运算符之一。
   - 如果输入了其他字符（如 `%`、`x`、空输入），给出清晰提示并要求重新输入。
3. **执行计算（`calculate`）**：
   - 根据运算符计算两个数的结果。
   - **特别注意边界情况**：当运算符为 `/` 且第二个数为 `0` 时，不能直接相除引发 `ZeroDivisionError`，必须给出明确错误提示（如返回 `None` 并在外层提示“除数不能为 0”）。
4. **主流程（`main`）**：
   - 展示欢迎信息、依次读取第一个数字、运算符、第二个数字。
   - 打印完整算式与结果（例如 `10.0 + 5.0 = 15.0`）。
   - 进阶加分：支持询问用户是否继续下一轮计算（输入 `y` 继续，`n` 退出）。

### 必测用例清单
运行 `python exercise.py`，手动逐个测试以下场景：
- 正常加减乘除：`12 + 8`、`10 - 3.5`、`4 * 2.5`、`9 / 2`
- 负数输入：`-5 + 3`、`-2 * -4`
- 非数字输入：`abc`、直接按回车（空输入）、`12a`
- 无效运算符：`^`、`加`、直接回车
- 除数为 0：`10 / 0`、`10 / 0.0`

---

## 常见坑与排错指南

1. **`TypeError: can only concatenate str (not "int") to str`**
   - **原因**：把 `input()` 得到的字符串直接和数字做 `+`，或者反过来把字符串和数字拼在一起打印。
   - **排查**：用 `print(type(x))` 检查变量类型；做计算先转 `float`/`int`，拼接输出用 `print(a, b)` 或 f-string。
2. **`ValueError: invalid literal for int() with base 10: '3.14'`**
   - **原因**：`int("3.14")` 不能直接把小数字符串转成整数。
   - **修复**：通用计算器应使用 `float()`，或者先 `int(float("3.14"))`。
3. **把变量起名为 `input` 或 `str` 导致后续 `TypeError: 'str' object is not callable`**
   - **原因**：写了类似 `input = "hello"` 的代码，覆盖了 Python 内置的 `input()` 函数。
   - **修复**：立即改变量名（如 `user_input`），切勿使用内置函数名作为变量名。
4. **中文乱码或终端找不到 `python` 命令**
   - **原因**：Windows 安装 Python 时未勾选“Add python.exe to PATH”。
   - **修复**：重新运行 Python 安装包选择 Modify 并勾选加入 PATH，或使用 `py --version` 检查 Windows Python Launcher。
5. **浮点数精度看起来“怪怪的”：`0.1 + 0.2 == 0.30000000000000004`**
   - **原因**：计算机用二进制表示小数，`0.1` 和 `0.2` 在二进制中是无限循环小数，属于 IEEE 754 标准特性，不是你的代码写错了。
   - **处理**：展示结果时可以用 `round(result, 6)` 或格式化保留小数位（明天会学 f-string）。

---

## 自测问答（不看资料能讲出来才算过）

1. `x = 10` 和 `x == 10` 有什么本质区别？
2. 为什么运行 `input("数字1: ") + input("数字2: ")` 输入 `1` 和 `2` 时，结果是 `"12"` 而不是 `3`？
3. `int("3.8")`、`float("3.8")`、`int(3.8)` 分别会得到什么结果？哪个会报错？
4. Python 中 `=` 赋值操作在执行顺序上是先算左边还是先算右边？请举例说明 `count = count + 1` 是怎么工作的。
5. 在终端里直接敲 `python` 进入交互模式，和运行 `python exercise.py` 有什么使用场景上的区别？

---

## 延伸阅读

- Python 官方教程 - 第 3 章 Python 速览（数字与文本）：<https://docs.python.org/zh-cn/3/tutorial/introduction.html>
- Python 内置函数 `print`、`input`、`type`、`int`、`float`：<https://docs.python.org/zh-cn/3/library/functions.html>
- CS50P Lecture 0 — Functions, Variables：<https://cs50.harvard.edu/python/2022/notes/0/>
