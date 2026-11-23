# Day 5｜11 月 27 日：函数与代码复用

## 今日学习目标（当天应掌握）

- 掌握函数的定义（`def`）、调用、位置参数、默认参数、关键字参数与返回值（`return`）。
- 理解局部变量、全局变量和 LEGB 作用域规则，避免滥用 `global`。
- 理解函数拆分的工程思想（单一职责原则），能把复杂流程拆解为多个职责清晰的小函数。
- 理解简单递归的基本概念（基线条件 + 递归步骤）。
- 能将 Day 4 的学生成绩管理程序彻底重构为**模块化函数结构**，消除重复代码。

---

## 今日时间表

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 学习函数定义与调用、参数、返回值、默认参数与关键字参数 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 2 小时 | 学习局部变量与全局变量、作用域、函数拆分原则及简单递归概念；阅读 `exercise.py` 重构框架 |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 将成绩管理程序拆分为独立函数并运行测试，验证每个核心函数的输入输出 |
| 14:45–15:15 | 30 分钟 | 在 `notes.md` 总结函数设计原则；完成 Git 提交 |

---

## 核心知识精讲

### 1. 函数定义、参数与返回值

函数就是把一段完成**特定小任务**的代码封装起来，给它起一个清晰的名字，以后可以反复调用。

```python
def calculate_discount(price, rate=0.9, member_bonus=0):
    """计算商品折后价（不低于 0）。"""
    final_price = price * rate - member_bonus
    return max(0.0, round(final_price, 2))

# 1. 位置参数调用
print(calculate_discount(100))                     # 90.0（使用默认参数）
print(calculate_discount(100, 0.8))                # 80.0

# 2. 关键字参数调用（可读性极强，参数顺序可调换）
print(calculate_discount(price=200, member_bonus=15))  # 165.0
```

> **`print` vs `return`（初学者最容易混淆！）**：
> - `print()` 只是把文字显示在屏幕上，调用者**拿不到**计算结果。
> - `return` 把结果**交还给调用者**，函数遇到 `return` 会立即结束执行。
> - 如果函数没有写 `return`，Python 默认返回 `None`。
> - **工程好习惯**：数据计算/查找类函数应该 `return` 数据，而不是在里面直接 `print`；把“核心业务逻辑”和“界面打印/输入交互”分开，代码才容易复用和测试！

---

### 2. 返回多个值（本质是返回元组）

```python
def get_min_max(numbers):
    return min(numbers), max(numbers)  # 返回一个二元组

low, high = get_min_max([70, 95, 82])
print(f"最低分={low}, 最高分={high}")
```

---

### 3. 作用域：局部变量 vs 全局变量

- **局部变量**：在函数内部定义的变量，只在函数执行期间存在，函数结束后销毁。
- **全局变量**：在函数外部（模块顶层）定义的变量，函数内可以**读取**，但不能直接**重新赋值**（除非显式声明 `global`，但工程上**强烈不推荐**滥用 `global`！）。

```python
TAX_RATE = 0.08  # 全局常量（全大写命名，只读不改，是好习惯）

def compute_tax(amount):
    tax = amount * TAX_RATE  # 局部变量 tax，读取全局常量 TAX_RATE
    return tax

# 推荐做法：通过参数传进去、通过 return 传出来，而不是依赖全局变量！
```

**可变对象（如 `list` / `dict`）作为参数传给函数时要特别留意**：
在函数内直接调用 `students.append(...)` 会修改外部传入的那个列表本身（因为传的是引用），这是常见做法，但务必在函数文档字符串中写清楚“会原地修改列表”或“返回新列表”。

---

### 4. 简单递归概念（Recursion）

递归就是**函数调用自己**，把大问题缩小成同类的更小问题。任何正确的递归都必须同时具备两个要素：
1. **基线条件（Base Case）**：什么时候停止递归，不再继续调用自己（否则会报 `RecursionError`）。
2. **递归步骤（Recursive Step）**：每次调用让问题规模严格变小，逐步逼近基线条件。

```python
def factorial(n):
    """计算 n 的阶乘：n! = n * (n-1)!，0! = 1"""
    if n <= 1:          # 1. 基线条件（停止点）
        return 1
    return n * factorial(n - 1)  # 2. 递归步骤（规模缩小）

print(factorial(5))  # 120
```

> 什么时候用递归，什么时候用循环？树结构/目录遍历/嵌套 JSON 展开适合递归；普通的线性计数或列表求和直接用循环更简单、效率更高。

---

### 5. 好函数的 4 条设计原则

1. **单一职责（SRP）**：一个函数只做一件事。例如 `find_student_by_id` 只负责查，不负责打印也不负责 `input()`。
2. **短小清晰**：单个函数尽量控制在 15–30 行以内；如果发现嵌套超过 3 层，就该拆分了。
3. **不靠全局变量偷偷通信**：需要什么数据就通过参数传进来，产出什么结果就通过 `return` 返回。
4. **动词开头命名 + 写 Docstring**：如 `add_student`、`delete_student`、`calculate_stats`，一眼看懂做什么。

---

## 动手练习说明

打开本目录下的 [`exercise.py`](./exercise.py)。昨天我们把整个学生成绩管理系统塞进了 `main()` 的一个大 `while` 循环里（超过 80 行）。今天我们要完成**架构级重构**，并补一道简单递归热身题！

### Part 1：简单递归练习（10 分钟）
- 实现 `recursive_sum(numbers)`：用递归计算数字列表的总和（基线条件：空列表返回 `0`；递归步骤：`numbers[0] + recursive_sum(numbers[1:])`）。

### Part 2：学生成绩管理系统函数化重构（核心任务）
按“**数据逻辑层**”与“**命令行交互层**”分离的思路，完成以下函数：

**数据逻辑函数（不直接调用 `input()`，方便独立测试！）：**
1. `find_student_by_id(students, student_id)`：按学号精确查找，找到返回该学生字典，找不到返回 `None`。
2. `add_student(students, student_id, name, subject, score)`：校验学号不重复、分数合法（0~100），成功添加返回 `(True, "添加成功")`，失败返回 `(False, 错误原因)`。
3. `search_students(students, keyword)`：按学号或姓名关键字（不区分大小写）查找，返回匹配的学生列表。
4. `delete_student(students, student_id)`：按学号删除学生，成功返回被删除的学生字典，不存在返回 `None`。
5. `calculate_stats(students)`：计算并返回统计字典（人数、平均分、最高分学生、最低分学生、去重科目集合）；空列表返回 `None`。

**交互与展示函数（负责 `input()` / `print()`）：**
6. `print_students(students, sort_by_score=True)`：支持用默认参数控制是否按成绩降序排列并格式化打印表格。
7. `handle_add(students)`、`handle_search(students)`、`handle_delete(students)`、`handle_stats(students)`：分别负责读取用户输入、调用上面的数据逻辑函数、打印友好反馈。
8. `main()`：主函数变得极其清爽（不超过 25 行），只负责循环展示菜单并调度各个 `handle_*` 函数。

### 必测自检
文件末尾提供了 `run_logic_tests()`，你可以直接取消注释运行断言测试——**这正是把“数据逻辑”与 `input()` 解耦后获得的巨大工程好处：不用每次手动敲键盘也能自动测试！**

---

## 常见坑与排错指南

1. **可变默认参数陷阱（Python 最著名的坑之一！）**
   - 错误写法：`def add_item(item, bucket=[]): bucket.append(item); return bucket`
   - **原因**：默认列表 `[]` 只在函数定义时创建一次，后续每次调用都会共用同一个列表！
   - **正确写法**：默认参数写 `None`，在函数体内初始化：
     ```python
     def add_item(item, bucket=None):
         if bucket is None:
             bucket = []
         bucket.append(item)
         return bucket
     ```
2. **忘记写 `return`，调用处收到 `None`**
   - 表现：函数里用 `print(result)` 看起来输出了，但外面 `x = my_func()` 后 `x` 却是 `None`，接着报 `TypeError: unsupported operand type(s) for +: 'NoneType' and 'int'`。
3. **`UnboundLocalError: cannot access local variable 'x' where it is not associated with a value`**
   - **原因**：函数内试图修改一个同名全局变量（如 `count += 1`），Python 把 `count` 识别为局部变量，但在赋值前找不到它的初始值。
   - **修复**：不要改全局变量，改为通过参数传入并 `return` 新值。
4. **递归忘记基线条件导致 `RecursionError: maximum recursion depth exceeded`**
   - 排查方法：先在纸上追踪 `n=0`、`n=1`、`n=2` 时函数是否一定会命中停止条件。
5. **关键字参数写在位置参数前面报 `SyntaxError`**
   - 例如 `func(rate=0.8, 100)` 非法；所有位置参数必须排在关键字参数之前。

---

## 自测问答（不看资料能讲出来才算过）

1. `print()` 和 `return` 有什么本质区别？为什么推荐把数据计算逻辑和 `input()/print()` 拆成不同函数？
2. 什么是位置参数、默认参数和关键字参数？为什么默认参数绝对不能写成 `items=[]`？
3. 为什么工程代码中一般不鼓励使用 `global` 关键字？替代方案是什么？
4. 写一个正确的递归函数必须包含哪两个要素？缺少第一个会发生什么？
5. 如果你在函数 `foo(students)` 里调用了 `students.append(new_student)`，函数外部的 `students` 列表会变化吗？为什么？

---

## 延伸阅读

- Python 官方教程 - 第 4.7–4.9 节 定义函数与参数详解：<https://docs.python.org/zh-cn/3/tutorial/controlflow.html#defining-functions>
- Python 官方 FAQ - 为什么默认参数会在调用间共享：<https://docs.python.org/zh-cn/3/faq/programming.html#why-are-default-values-shared-between-objects>
- CS50P Lecture 0（Functions 部分）：<https://cs50.harvard.edu/python/2022/notes/0/>
