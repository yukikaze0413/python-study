# Day 10｜12 月 2 日：Python 常用高级特性

## 当天应掌握

- 能阅读并正确使用常见 Python 高级语法：列表推导式、字典推导式、`lambda`、`enumerate()`、`zip()`。
- 理解迭代器（Iterator）与生成器（Generator）的工作原理及 `yield` 的用法。
- 理解生成器在**按需计算、节省内存**方面的工程价值，并能编写日志文件逐行读取与统计程序。

---

## 今日学习时间表

| 时间 | 时长 | 任务 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 学习列表推导式、字典推导式、`lambda` |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 2 小时 | 学习迭代器、生成器、`yield`、`enumerate()`、`zip()` |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 在 `exercise.py` 中基于 `sample.log` 编写日志逐行读取和统计程序 |
| 14:45–15:15 | 30 分钟 | 总结迭代器与生成器的作用，填写 `notes.md`，完成今日 Git Commit |

---

## 核心知识精讲

### 1. 列表推导式与字典推导式（Comprehensions）

推导式是 Python 最具代表性的简洁写法，用一行清晰表达“从已有可迭代对象变换/筛选生成新容器”：

```python
nums = [1, 2, 3, 4, 5, 6]

# 列表推导式：[表达式 for 变量 in 可迭代对象 if 条件]
even_squares = [n * n for n in nums if n % 2 == 0]
print(even_squares)  # [4, 16, 36]

# 字典推导式：{键表达式: 值表达式 for ...}
words = ["python", "agent", "rag"]
word_lengths = {w: len(w) for w in words}
print(word_lengths)  # {'python': 6, 'agent': 5, 'rag': 3}

# 常见技巧：翻转或筛选字典
scores = {"Alice": 92, "Bob": 58, "Cindy": 85}
passed = {name: score for name, score in scores.items() if score >= 60}
print(passed)  # {'Alice': 92, 'Cindy': 85}
```

> **可读性原则**：推导式最多写一层循环和简单条件；如果嵌套超过两层或逻辑复杂，老老实实写普通 `for` 循环，代码是给人读的！

---

### 2. `lambda` 匿名函数

`lambda` 用于定义**只有一行表达式的简短临时函数**，最常作为 `sorted()`、`min()`、`max()` 的 `key` 参数：

```python
# 普通写法 vs lambda 写法
tasks = [
    {"title": "写周报", "priority": 2},
    {"title": "修线上 Bug", "priority": 1},
    {"title": "看论文", "priority": 3},
]

# 按 priority 从小到大排序
sorted_tasks = sorted(tasks, key=lambda item: item["priority"])
print([t["title"] for t in sorted_tasks])  # ['修线上 Bug', '写周报', '看论文']
```

> **不要滥用 `lambda`**：PEP 8 明确不推荐 `f = lambda x: x + 1`（既然要起名字，直接用 `def` 定义函数，报错时堆栈信息更清晰）。

---

### 3. `enumerate()` 与 `zip()`

这两个内置函数能让你彻底告别丑陋的 `for i in range(len(items)):`：

```python
fruits = ["apple", "banana", "cherry"]

# enumerate(iterable, start=1)：同时拿到索引和元素
for idx, fruit in enumerate(fruits, start=1):
    print(f"{idx}. {fruit}")

# zip(seq1, seq2)：并行配对多个序列（以最短序列为准）
names = ["Alice", "Bob", "Cindy"]
roles = ["backend", "agent", "rag"]
for name, role in zip(names, roles):
    print(f"{name} -> {role}")

# 配合 dict() 快速构建字典
role_map = dict(zip(names, roles))
print(role_map)  # {'Alice': 'backend', 'Bob': 'agent', 'Cindy': 'rag'}
```

---

### 4. 迭代器（Iterator）与生成器（Generator）

#### 为什么需要它们？

假设你有一个 **10GB 的服务器日志文件**。如果你写 `lines = f.readlines()`，Python 会尝试一次性把 10GB 数据全读进内存，程序立刻因为内存溢出（OOM）崩溃。

而如果你**每次只读一行、处理一行、扔掉一行**，整个过程只需要几 KB 内存！这就是**惰性求值（Lazy Evaluation）**的威力。

#### 可迭代对象（Iterable）vs 迭代器（Iterator）

- **可迭代对象**（如 `list`、`dict`、`str`、文件对象）：可以被 `for` 循环遍历的对象（实现了 `__iter__`）。
- **迭代器**：记住当前遍历位置，每次调用 `next(it)` 吐出下一个元素，耗尽后抛出 `StopIteration`（同时实现了 `__iter__` 和 `__next__`）。**迭代器只能单向消费一次！**

#### 生成器函数（`yield`）与生成器表达式

只要函数体里出现了 `yield` 关键字，这个函数就变成了**生成器函数**。调用它不会立刻执行函数体，而是返回一个**生成器对象**（一种极其好写的迭代器）：

```python
def countdown(n):
    """每次 next() 执行到 yield 暂停并交出一个值，下次从暂停处继续。"""
    while n > 0:
        yield n
        n -= 1


gen = countdown(3)
print(next(gen))  # 3
print(next(gen))  # 2
for num in gen:   # 从剩下的继续
    print(num)    # 1

# 生成器表达式：把列表推导式的 [] 换成 ()
# 不占整块内存，按需计算
total = sum(x * x for x in range(1_000_000))
print("平方和：", total)
```

> **在 AI / 后端工程中的真实应用**：
> - 读取超大日志/数据集（JSONL、CSV）逐行清洗，防止爆内存。
> - LLM 流式输出（Streaming）本质上就是生成器不断 `yield` 新生成的 token！

---

## 动手练习说明

同目录下已经为你准备了一份模拟后端应用日志 [sample.log](sample.log)（包含 `DEBUG`、`INFO`、`WARNING`、`ERROR` 记录，还故意混入了空行和格式异常的行来考验你的健壮性）。

请打开 [exercise.py](exercise.py)，按要求完成日志逐行读取与统计程序：

### 日志格式说明

正常日志行格式为：
```text
2026-12-02 09:15:03 | ERROR | auth | Token expired for user_id=42
```
以 `|` 分隔为 4 个部分：`timestamp`、`level`、`module`、`message`（注意各部分两侧有空格需要 `.strip()`）。

### 需要实现的函数

1. **`read_log_lines(filepath)`（生成器函数）**：
   - 使用 `with open(..., encoding="utf-8")` 逐行读取文件，**严禁调用 `.read()` 或 `.readlines()`**！
   - 使用 `enumerate(f, start=1)` 记录行号。
   - 跳过空行，逐行 `yield (line_no, cleaned_line)`。
2. **`parse_log_stream(line_stream)`（生成器函数）**：
   - 接收 `read_log_lines` 产出的生成器，继续以流式方式 `yield` 解析后的字典：
     `{"line_no": ..., "timestamp": ..., "level": ..., "module": ..., "message": ...}`
   - 如果某一行拆分后不是 4 段（格式损坏），安全跳过而不让程序崩溃（可选：打印或忽略）。
3. **`filter_by_level(record_stream, target_level)`（生成器函数）**：
   - 惰性过滤出指定日志级别（大小写不敏感）的记录。
4. **`analyze_logs(filepath)`**：
   - 串起上述生成器，统计并返回结果字典：
     - `total_valid`：有效日志总条数
     - `level_counts`：各级别数量字典（如 `{"INFO": ..., "ERROR": ...}`）
     - `module_counts`：各模块日志数量字典
     - `top_modules`：使用 `sorted(..., key=lambda ..., reverse=True)` 按日志量降序排列的 `(module, count)` 列表
     - `error_messages`：使用**列表推导式**或循环收集所有 `ERROR` 级别日志的 `"第{line_no}行 [{module}] {message}"` 字符串列表
     - `level_ratios`：使用**字典推导式**计算各级别占比（保留 2 位小数，如 `0.25`）
5. **`format_report(stats)`**：
   - 结合 `zip()` / `enumerate()` 输出一份美观的文本统计报告。

### 运行验证

```powershell
python exercise.py
```

---

## 常见坑与排错指南

1. **生成器被“消费空”了，第二次遍历什么都没有**
   - 症状：先 `list(gen)` 看了一眼长度，紧接着 `for x in gen:` 发现循环一次都没执行。
   - 原因：生成器/迭代器是一次性的，走到底就耗尽了。
   - 解决：要么在一次遍历中完成所有统计（流式单遍扫描，最省内存！），要么在需要重复遍历时重新调用生成器函数。

2. **在生成器函数里误写 `return result` 替代 `yield`**
   - 症状：遍历生成器时得到空结果，或者完全没拿到预期数据。
   - 原因：生成器里的 `return` 表示终止迭代（触发 `StopIteration`），交出数据必须用 `yield`。

3. **读取中文日志文件在 Windows 上报 `UnicodeDecodeError`**
   - 报错：`UnicodeDecodeError: 'gbk' codec can't decode byte ...`
   - 原因：Windows 中文系统下 `open()` 默认编码是 `gbk`，而现代日志和代码文件几乎都是 `utf-8`。
   - 解决：**永远显式传 `encoding="utf-8"`**，即 `open(filepath, "r", encoding="utf-8")`。

4. **`zip()` 长度不一致导致悄悄截断数据**
   - 原因：`zip([1, 2, 3], ["a", "b"])` 只产出 2 对，多余的 `3` 会被静默丢弃。
   - 解决：Python 3.10+ 可以在确认长度应当一致时传 `zip(a, b, strict=True)`，长度不等立刻报错提醒你。

---

## 自测问答（不看资料能讲出来才算过）

1. 列表推导式 `[x * 2 for x in range(1000000)]` 和生成器表达式 `(x * 2 for x in range(1000000))` 在内存占用和执行时机上有什么本质区别？
2. 解释什么是可迭代对象（Iterable）、迭代器（Iterator）和生成器（Generator）？三者是什么关系？
3. 为什么读取大型日志文件时推荐用 `yield` 写流式处理管道，而不是先 `readlines()` 再层层返回大列表？
4. `lambda` 适合用在什么地方？什么情况下不应该用 `lambda`？
5. 如果把一个生成器同时传给两个统计函数，第二个函数拿到空数据，这是什么原因造成的？怎么解决？

---

## 延伸阅读

- Python 官方教程 - 数据结构（含列表推导式）：https://docs.python.org/3/tutorial/datastructures.html#list-comprehensions
- Python 官方教程 - 迭代器与生成器（9.8–9.10 节）：https://docs.python.org/3/tutorial/classes.html#iterators
- Python 官方文档 - 内置函数 `enumerate`、`zip`、`sorted`：https://docs.python.org/3/library/functions.html
