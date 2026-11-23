# Day 3｜11 月 25 日：条件判断与循环

## 今日学习目标（当天应掌握）

- 熟练使用 `if`、`elif`、`else` 与条件表达式控制程序分支。
- 理解 Python 中的真值判断（Truthy / Falsy）与布尔逻辑短路。
- 熟练使用 `for`、`while` 循环及 `range()` 遍历序列和重复执行任务。
- 分清 `break` 与 `continue` 的执行效果，能避免和排查无限循环问题。
- 独立完成**猜数字游戏**与**成绩等级判断程序**。

---

## 今日时间表

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 学习 `if`、`elif`、`else`、条件表达式（三元运算符）和布尔逻辑 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 2 小时 | 学习 `for`、`while`、`range()`、`break`、`continue`；开始编写 `exercise.py` |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 完成并测试猜数字游戏和成绩等级判断程序，重点测试边界分数和异常输入 |
| 14:45–15:15 | 30 分钟 | 在 `notes.md` 总结条件与循环的适用场景；提交 Git |

---

## 核心知识精讲

### 1. `if`、`elif`、`else` 与缩进规则

Python 不使用 `{}` 划分代码块，而是严格依赖**缩进（推荐 4 个空格）**。条件分支从上往下依次判断，**只要命中第一个为 `True` 的分支，后面的 `elif` 和 `else` 都不会再执行**：

```python
temperature = 28

if temperature >= 35:
    print("高温预警")
elif temperature >= 25:
    print("天气较热")
elif temperature >= 15:
    print("温度适宜")
else:
    print("天气偏凉")
```

> **分支顺序非常重要！** 如果把 `elif temperature >= 15` 写在 `>= 25` 前面，那么 `28` 会先命中 `>= 15`，永远走不到 `>= 25`！

#### 条件表达式（单行三元写法）
适合简单的二选一赋值，复杂逻辑仍应写完整 `if/else` 保持可读性：

```python
score = 72
status = "及格" if score >= 60 else "不及格"
```

---

### 2. 真值测试（Truthy / Falsy）

在 `if` 和 `while` 的条件位置，以下值会被自动视为 `False`（Falsy），其他几乎都是 `True`：
- `False`、`None`
- 数字 `0`、`0.0`
- 空容器：`""`（空串）、`[]`（空列表）、`{}`（空字典）、`set()`（空集合）、`()`（空元组）

```python
username = input("请输入昵称：").strip()
if not username:  # 比 if len(username) == 0: 更地道
    print("昵称不能为空！")
```

---

### 3. `for` 循环与 `range()`

当你**知道要遍历哪些元素**或**明确知道循环次数**时，优先使用 `for` 循环。

```python
# range(stop): 0 到 stop-1
for i in range(5):
    print(i, end=" ")  # 0 1 2 3 4
print()

# range(start, stop, step)
for num in range(1, 10, 2):
    print(num, end=" ")  # 1 3 5 7 9
print()

# 倒计时：步长为负数
for sec in range(3, 0, -1):
    print(f"倒计时 {sec}...")

# 同时获取索引和元素：enumerate()
fruits = ["apple", "banana", "cherry"]
for idx, fruit in enumerate(fruits, start=1):
    print(f"{idx}. {fruit}")
```

---

### 4. `while` 循环与防止死循环

当你**不确定循环次数**、需要一直运行直到满足某个条件（例如菜单交互、用户输入直到合法、猜数字直到猜中）时，使用 `while` 循环。

```python
attempts = 0
max_attempts = 3

while attempts < max_attempts:
    pwd = input("请输入口令：")
    attempts += 1  # 千万别忘了更新循环条件变量！
    if pwd == "python":
        print("验证通过！")
        break
    print(f"口令错误，还剩 {max_attempts - attempts} 次机会。")
```

> **如何避免无限循环？** 写每个 `while` 循环时自检两件事：
> 1. 条件变量在循环体内是否**一定会发生变化**？
> 2. 如果用 `while True:`，循环体内是否至少有一条可达的 `break` 或 `return` 路径？
> 如果不小心写出死循环，在终端按 **`Ctrl + C`** 强制中断程序。

---

### 5. `break`、`continue` 与循环的 `else`（了解）

- `break`：**立即终止**当前所在的整个循环，跳到循环后面的代码。
- `continue`：**跳过本次循环剩余代码**，直接进入下一次循环判断。

```python
for n in range(1, 10):
    if n % 2 == 0:
        continue  # 跳过偶数，不打印
    if n > 7:
        break     # 大于 7 时彻底退出循环
    print(n, end=" ")  # 输出：1 3 5 7
```

**生成随机整数**（猜数字游戏需要用到标准库 `random`）：

```python
import random

secret = random.randint(1, 100)  # 包含两端：1 到 100 之间的随机整数
```

---

## 动手练习说明

打开本目录下的 [`exercise.py`](./exercise.py)，按 `# TODO:` 完成两个经典控制流小项目，并通过一个菜单把它们串起来：

### 任务 A：成绩等级判断程序（`evaluate_grade` & `run_grade_evaluator`）
1. **`evaluate_grade(score)`**：
   - 输入成绩 `score`（0 到 100 之间的数字）。
   - 若 `score < 0` 或 `score > 100`，返回 `None`（表示成绩非法）。
   - 等级划分标准：
     - `90 <= score <= 100` -> `"A (优秀)"`
     - `80 <= score < 90` -> `"B (良好)"`
     - `70 <= score < 80` -> `"C (中等)"`
     - `60 <= score < 70` -> `"D (及格)"`
     - `0 <= score < 60` -> `"F (不及格)"`
2. **`run_grade_evaluator()`**：
   - 使用 `while` 循环让用户连续输入成绩并输出等级，输入 `q` 退出返回主菜单。
   - 统计本轮一共输入了多少个**有效成绩**、平均分、最高分、最低分以及及格率，退出时打印汇总。
   - 非数字或超出 `[0, 100]` 的输入必须拦截提示，不得计入统计。

### 任务 B：猜数字游戏（`play_guessing_game`）
1. 使用 `random.randint(1, 100)` 生成目标数字。
2. 最多允许猜 `7` 次（可以通过参数 `max_attempts=7` 控制）。
3. 每次提示当前是第几次猜测，读取用户输入：
   - 若用户输入 `q`，提前放弃并揭晓答案。
   - 若输入不是整数，提示重输且**不消耗**猜测次数（提示：用 `continue`！）。
   - 若输入超出 `1~100` 范围，友好提示且不消耗次数。
   - 若猜大了提示“太大了”，猜小了提示“太小了”；猜中则祝贺并打印总共猜了多少次，立即 `break`。
4. 如果 7 次都没猜中，游戏结束并揭晓正确答案。

### 必测用例清单
- 成绩边界值：`100`、`90`、`89.5`、`80`、`60`、`59.9`、`0`、`-1`、`101`、`"abc"`、未输入有效成绩直接 `q`（注意不能除以 0！）。
- 猜数字边界：输入非整数不扣次数、输入 `0` 或 `101` 不扣次数、中途输入 `q` 退出、第 1 次猜中、第 7 次猜中、7 次用完失败。

---

## 常见坑与排错指南

1. **`while` 循环里用了 `continue`，跳过了计数器更新导致死循环**
   - 例如把 `count += 1` 写在 `continue` 后面，结果每次触发 `continue` 时 `count` 永远不变。
   - 排查原则：明确区分“本次是否算作有效尝试”，只在需要计次的位置更新计数。
2. **用 `elif` 时条件区间有遗漏或重叠**
   - 例如写了 `score > 90` 和 `score < 90`，漏掉了 `score == 90`！
   - 养成习惯：**画数轴检查每个临界点**（`0`, `60`, `70`, `80`, `90`, `100`）。
3. **写成了多个并列 `if` 而不是 `if / elif`**
   - 如果把成绩判断写成多个独立 `if score >= 90:`、`if score >= 80:`，输入 `95` 会同时满足多个条件，结果被后面覆盖！
4. **混淆 `=` 和 `==`**
   - 在 `if x = 5:` 里写单等号会直接报 `SyntaxError`；比较相等必须是 `==`。
5. **在计算平均分时遇到 `ZeroDivisionError`**
   - 如果用户一个有效成绩都没输就直接按 `q`，`count == 0`，做 `total / count` 就会报错。退出统计前务必判断 `if count > 0:`。

---

## 自测问答（不看资料能讲出来才算过）

1. 什么时候应该用 `for` 循环，什么时候应该用 `while` 循环？请各举一个真实开发场景。
2. `break` 和 `continue` 的区别是什么？如果在一个嵌套循环（双层循环）的内层执行 `break`，外层循环会退出吗？
3. `range(1, 10, 2)` 和 `range(5, 0, -1)` 分别会生成哪些数字？
4. 为什么 `if score >= 60:` 放在 `if score >= 90:` 前面会导致逻辑 bug？
5. 在 Python 中，空字符串 `""`、数字 `0`、空列表 `[]` 在 `if` 条件中会被判定为 `True` 还是 `False`？

---

## 延伸阅读

- Python 官方教程 - 第 4 章 深入流程控制（`if`、`for`、`range`、`break`、`continue`）：<https://docs.python.org/zh-cn/3/tutorial/controlflow.html>
- Python `random` 标准库文档：<https://docs.python.org/zh-cn/3/library/random.html>
- CS50P Lecture 1 (Conditionals) & Lecture 2 (Loops)：<https://cs50.harvard.edu/python/2022/notes/1/>
