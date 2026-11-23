# Day 4｜11 月 26 日：列表、元组、字典与集合

## 今日学习目标（当天应掌握）

- 掌握列表（`list`）的创建、索引、切片以及 `append()`、`remove()`、`pop()`、`sort()` 等常用操作。
- 理解元组（`tuple`）、字典（`dict`）、集合（`set`）的特点，能根据场景选择最合适的数据结构。
- 熟练操作字典的键值对（增删改查、`.get()`、`.items()`、`.keys()`、`.values()`）。
- 能熟练遍历列表、字典，并用“列表嵌套字典”或“字典嵌套字典”保存结构化数据。
- 独立编写一个**学生成绩管理程序**，支持添加、查询、删除、列表展示与统计排名。

---

## 今日时间表

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 学习 `list` 的创建、索引、切片及 `append()`、`remove()`、`pop()`、`sort()` |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 2 小时 | 学习 `tuple`、`dict`、`set`、字典键值对与遍历；规划学生成绩数据结构并开始编写 `exercise.py` |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 完善学生成绩管理程序的添加、查询、修改、删除、排序与去重统计，并全面测试边界情况 |
| 14:45–15:15 | 30 分钟 | 在 `notes.md` 对比总结四大容器的异同与典型使用场景；提交 Git |

---

## 核心知识精讲

### 1. 列表（`list`）：有序、可变的万能序列

列表用方括号 `[]` 表示，适合存放**一组按顺序排列、允许重复、需要增删修改**的数据。

```python
scores = [88, 95, 72]

# 增
scores.append(90)          # 末尾追加 -> [88, 95, 72, 90]
scores.insert(1, 100)      # 在索引 1 处插入 -> [88, 100, 95, 72, 90]

# 查与切片
print(scores[0], scores[-1], scores[1:3])

# 改
scores[0] = 89

# 删
scores.remove(72)          # 按“值”删除第一个匹配项（不存在会报 ValueError）
last_one = scores.pop()    # 弹出并返回最后一个元素（也可传索引如 pop(0)）

# 排序
scores.sort(reverse=True)  # 原地降序排序，返回 None！
# 如果不想修改原列表，用内置函数 sorted(scores) 返回新列表
```

---

### 2. 元组（`tuple`）：有序、不可变的固定记录

元组用圆括号 `()` 表示，创建后不能增删改，适合存放**不应被意外篡改的配置、坐标、固定返回值**。

```python
point = (116.4, 39.9)
# 元组解包（非常常用！）
lng, lat = point
print(f"经度={lng}, 纬度={lat}")

# 注意：单元素元组必须加逗号！
single_tuple = ("only_one",)  # 少了逗号就是普通字符串 ("only_one")
print(type(single_tuple))     # <class 'tuple'>
```

---

### 3. 字典（`dict`）：键值对映射，结构化数据的基石

以后无论是做 FastAPI 接口 JSON、PostgreSQL 查询结果，还是给 LLM 传 `messages = [{"role": "user", "content": "..."}]`，**核心全都是字典与列表的组合**！

字典用 `{key: value}` 表示，**键（key）必须唯一且不可变**（通常是字符串或整数），按 key 查找速度极快（平均 O(1)）。

```python
student = {
    "id": "S001",
    "name": "林晓",
    "score": 92.5,
    "tags": ["Python", "AI"],
}

# 查：推荐用 .get()，键不存在时返回默认值而不是直接崩溃 KeyError
print(student["name"])                # 林晓
print(student.get("email", "未填写")) # 未填写

# 增 / 改：键不存在就是新增，存在就是覆盖更新
student["score"] = 96.0
student["major"] = "CS"

# 删
removed_major = student.pop("major", None)  # 安全删除，不存在返回 None

# 遍历字典的三种方式
for key in student:
    print(key)

for value in student.values():
    print(value)

for key, value in student.items():  # 最常用！
    print(f"{key}: {value}")
```

---

### 4. 集合（`set`）：无序、自动去重

集合用 `{a, b, c}` 表示，**注意创建空集合必须用 `set()`**，因为 `{}` 是空字典！

```python
raw_tags = ["python", "rag", "python", "agent", "rag"]
unique_tags = set(raw_tags)     # 自动去重 -> {'python', 'rag', 'agent'}

unique_tags.add("fastapi")      # 添加元素
unique_tags.discard("not_exist")# 安全删除（不存在也不报错；remove 不存在会报错）

# 集合运算（交集、并集、差集）
team_a = {"Alice", "Bob", "Carol"}
team_b = {"Bob", "Dave"}
print(team_a & team_b)  # 交集: {'Bob'}
print(team_a | team_b)  # 并集: {'Alice', 'Bob', 'Carol', 'Dave'}
print(team_a - team_b)  # 差集: {'Alice', 'Carol'}
```

---

### 5. 四大容器选型速查表

| 容器 | 语法 | 有序？ | 可变？ | 允许重复？ | 典型场景 |
|---|---|---|---|---|---|
| `list` | `[1, 2, 3]` | 是 | 是 | 是 | 对话历史消息列表、学生列表、任务清单 |
| `tuple` | `(1, 2)` | 是 | **否** | 是 | 函数多返回值、经纬度坐标、固定选项白名单 |
| `dict` | `{"k": "v"}` | 是(3.7+) | 是 | 键唯一 | 单条学生记录、JSON 对象、按 ID 快速索引 |
| `set` | `{1, 2}` | 否 | 是 | **否** | 标签去重、权限白名单校验、`in` 高速判重 |

---

### 6. 结构化数据设计思路（列表 vs 字典）

表示多名学生记录时，常见有两种设计方式：
1. **列表嵌套字典**：`[{"id": "S001", "name": "Alice", "score": 90}, ...]`（适合顺序遍历、排序）。
2. **字典嵌套字典（按学号索引）**：`{"S001": {"name": "Alice", "score": 90}, ...}`（按学号查删极快，天然防止学号重复！）。

今天在练习中我们采用**列表嵌套字典**（方便练习列表遍历、按成绩排序、按姓名模糊查找），并配合 `set` 做学科/标签统计！

---

## 动手练习说明

打开本目录下的 [`exercise.py`](./exercise.py)，按 `# TODO:` 实现一个交互式**学生成绩管理程序**（数据存储在内存中，第 6 天再做文件持久化）。

### 数据模型约定
每条学生记录为一个字典，存放在列表 `students` 中：
```python
{
    "id": "S001",        # 学号（字符串，不允许重复）
    "name": "张三",      # 姓名（非空字符串）
    "subject": "Python", # 科目（非空字符串）
    "score": 88.5,       # 成绩（0~100 浮点数）
}
```

### 功能要求
程序运行后进入命令行菜单循环，支持以下功能：
1. **添加学生记录**：
   - 输入学号、姓名、科目、成绩。
   - 校验学号不能重复（提示：可以先收集已有学号或遍历检查）、姓名和科目不能为空、成绩必须在 `0~100` 之间。
2. **查看所有学生（支持按成绩降序展示）**：
   - 列表为空时提示“暂无学生记录”。
   - 使用 f-string 对齐打印表头与每一行记录；尝试使用 `sorted(..., key=..., reverse=True)` 按成绩从高到低展示。
3. **查询学生记录**：
   - 支持按学号精确查询，或按姓名包含关键词查询（不区分大小写）。
   - 未找到时给出明确提示。
4. **删除学生记录**：
   - 根据学号查找对应学生并删除，打印被删除的学生信息；若学号不存在则提示“未找到该学号”。
5. **查看班级统计信息**：
   - 计算并输出总人数、平均分、最高分学生、最低分学生。
   - 使用 **`set`** 统计当前共有哪些不同的科目（去重）。

### 必测用例清单
- 列表为空时直接执行“查看”“查询”“删除”“统计”。
- 添加重复学号（如连续添加两个 `S001`）应被拒绝。
- 添加非法成绩（`-5`、`105`、`"abc"`）应被拦截。
- 删除存在的学号 vs 删除不存在的学号。
- 添加多个不同科目的学生，验证 `set` 去重后的科目清单正确。

---

## 常见坑与排错指南

1. **`result = my_list.sort()` 得到 `None`**
   - **原因**：`list.sort()`、`list.append()`、`list.reverse()` 都是**原地修改列表**，返回值固定是 `None`。
   - **修复**：直接写 `my_list.sort()`，不要赋值；如果要保留原列表并拿到排序后的新列表，用 `new_list = sorted(my_list)`。
2. **用 `{}` 想创建空集合，结果创建了空字典**
   - 执行 `s = {}; s.add(1)` 会报 `AttributeError: 'dict' object has no attribute 'add'`。
   - **修复**：空集合永远写 `s = set()`。
3. **直接用 `student["phone"]` 取不存在的键导致 `KeyError`**
   - **修复**：不确定键是否存在时，用 `student.get("phone", "无")` 或先判断 `if "phone" in student:`。
4. **在 `for item in my_list:` 遍历列表的同时删除元素导致漏删**
   - **原因**：边遍历边 `remove()` 会让后面元素的索引前移，导致跳过紧邻的下一个元素。
   - **修复**：先找到要删除的索引再 `pop(idx)`，或者用新列表过滤保留项。
5. **列表浅拷贝陷阱：`b = a` 不是复制列表！**
   - `b = a` 只是给同一个列表贴了第二个标签，修改 `b` 时 `a` 也会一起变！
   - 需要副本时使用 `b = a.copy()` 或 `b = a[:]`。

---

## 自测问答（不看资料能讲出来才算过）

1. `list.sort()` 和内置函数 `sorted(list)` 有什么区别？
2. `tuple` 和 `list` 长得很像，既然 `list` 什么都能干，为什么 Python 还需要 `tuple`？
3. 为什么 `{}` 是空字典而不是空集合？怎么创建一个只包含 1 个元素的元组？
4. 访问字典元素时，`d[key]` 和 `d.get(key)` 的行为有什么不同？分别适合什么情况？
5. 如果有 10 万条用户 ID，需要频繁判断某个 ID 是否在黑名单里，应该把黑名单存成 `list` 还是 `set`？为什么？

---

## 延伸阅读

- Python 官方教程 - 第 5 章 数据结构：<https://docs.python.org/zh-cn/3/tutorial/datastructures.html>
- Python 排序指南（`sorted` 与 `key` 参数）：<https://docs.python.org/zh-cn/3/howto/sorting.html>
- CS50P Lecture 2（Lists & Dicts 部分）：<https://cs50.harvard.edu/python/2022/notes/2/>
