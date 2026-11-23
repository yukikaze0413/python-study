# Day 6｜11 月 28 日：文件操作、异常与 JSON

## 今日学习目标（当天应掌握）

- 掌握 `with open()` 上下文管理器读写本地文本文件，明确指定 `encoding="utf-8"`。
- 理解相对路径、绝对路径与现代路径处理模块 `pathlib.Path` 的基本用法。
- 掌握 JSON 数据格式以及 `json.load()`、`json.dump()`、`json.loads()`、`json.dumps()` 的区别。
- 掌握 `try`、`except`、`else`、`finally` 异常处理机制，能针对性捕获具体异常而非盲目“吞错”。
- 独立编写一个支持 **JSON 数据持久化**的学生信息管理程序，退出后重新运行数据不会丢失，并能优雅应对文件不存在、JSON 损坏等异常。

---

## 今日时间表

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 学习文件读取与写入、`with open()`、打开模式（`r`/`w`/`a`）和文件路径（`pathlib.Path`） |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 2 小时 | 学习 JSON 格式、`json.load()`/`json.dump()` 与 `try`/`except`/`finally`；开始编写 `exercise.py` |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 完成 JSON 学生信息管理程序并测试持久化；模拟文件缺失、JSON 格式损坏、非法输入等异常场景 |
| 14:45–15:15 | 30 分钟 | 全面检查代码异常处理是否合理；填写 `notes.md` 并完成 Git 提交 |

---

## 核心知识精讲

### 1. 用 `with open()` 安全读写文件

为什么一定要用 `with open(...) as f:`？因为离开 `with` 代码块时，**即使中间发生报错，Python 也会自动关闭文件句柄**，防止资源泄漏或数据没写完整。

```python
# 写入文件（"w" 模式会覆盖原文件，文件不存在会自动创建）
with open("demo.txt", "w", encoding="utf-8") as f:
    f.write("第一行：学习文件操作\n")
    f.write("第二行：记住加上 encoding='utf-8'\n")

# 追加写入（"a" 模式在末尾追加，常用于写日志）
with open("demo.txt", "a", encoding="utf-8") as f:
    f.write("第三行：追加内容\n")

# 读取整个文件（"r" 是默认模式）
with open("demo.txt", "r", encoding="utf-8") as f:
    content = f.read()
    print(content)

# 逐行读取（处理大文件时省内存）
with open("demo.txt", "r", encoding="utf-8") as f:
    for line in f:
        print(line.strip())
```

> **Windows 必记铁律**：Windows 默认文件编码常是 `gbk`，读写中文文件时**必须显式写 `encoding="utf-8"`**，否则极易遇到 `UnicodeDecodeError` 或中文乱码！

---

### 2. 文件路径与 `pathlib.Path`

在终端从不同目录运行 `python exercise.py` 时，如果直接写 `"students.json"`（相对路径），文件会生成在“当前工作目录”下，可能导致找不到同目录的数据文件！

使用标准库 `pathlib.Path` 结合 `__file__` 可以稳稳锚定**当前脚本所在目录**：

```python
from pathlib import Path

# 当前 .py 文件所在的目录
BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "students.json"  # 用 / 拼接路径，Windows/Linux 全兼容！

print("数据文件完整路径：", DATA_FILE)
print("文件是否存在：", DATA_FILE.exists())
```

---

### 3. JSON 格式与 `json` 模块

JSON（JavaScript Object Notation）是当今前后端接口、配置文件、LLM API 请求/响应以及结构化输出最通用的数据交换格式。

**JSON 与 Python 类型的对应关系**：
- JSON 对象 `{ "key": "value" }` <-> Python `dict`（注意 JSON 键名必须用**双引号**！）
- JSON 数组 `[1, 2, 3]` <-> Python `list`
- JSON `true` / `false` / `null` <-> Python `True` / `False` / `None`

**四个核心函数（记住带 `s` 的是 string 字符串，不带 `s` 的是文件对象）**：

```python
import json

records = [
    {"id": "S001", "name": "林晓", "score": 92.5},
    {"id": "S002", "name": "陈宇", "score": 84.0},
]

# 1. 写入 JSON 文件：json.dump(数据, 文件对象, ...)
with open("students_demo.json", "w", encoding="utf-8") as f:
    # ensure_ascii=False 让中文正常显示而不是 \u6797\u6653
    # indent=2 让 JSON 缩进排版清晰可读
    json.dump(records, f, ensure_ascii=False, indent=2)

# 2. 读取 JSON 文件：json.load(文件对象)
with open("students_demo.json", "r", encoding="utf-8") as f:
    loaded = json.load(f)
print(type(loaded), loaded[0]["name"])  # <class 'list'> 林晓

# 3. 与字符串互转：dumps / loads（后续调用 LLM API 解析 JSON 响应天天用！）
json_str = json.dumps(records, ensure_ascii=False)
parsed_back = json.loads(json_str)
```

---

### 4. 异常处理：`try` / `except` / `else` / `finally`

真实世界中文件可能被误删、磁盘可能只读、JSON 可能被人改坏了一行。异常处理让程序在出错时**可控降级或给出清晰提示**，而不是直接抛出晦涩的堆栈崩溃退出。

```python
import json

def safe_read_json(file_path):
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"提示：文件 {file_path} 不存在，将使用空列表初始化。")
        return []
    except json.JSONDecodeError as err:
        print(f"警告：JSON 格式损坏（第 {err.lineno} 行），请检查文件内容！")
        return []
    except OSError as err:
        print(f"文件读取失败：{err}")
        return []
    else:
        # 仅当 try 块完全没有发生异常时才执行
        print(f"成功加载 {len(data)} 条记录。")
        return data
    finally:
        # 无论是否发生异常、甚至上面已经 return，finally 都会执行（常用于清理资源或打日志）
        print("--- 文件读取流程结束 ---")
```

> **异常处理的黄金法则**：
> 1. **永远优先捕获具体异常**（如 `ValueError`、`FileNotFoundError`、`json.JSONDecodeError`），不要动不动写裸 `except:` 把真正的代码 Bug 悄悄吞掉！
> 2. `try` 块里只放**可能出错的那几行代码**，不要把整个 `main()` 100 行全包在一个 `try` 里。

---

## 动手练习说明

打开本目录下的 [`exercise.py`](./exercise.py)，参考同目录提供的示例数据文件 [`sample_students.json`](./sample_students.json)，完成一个**带 JSON 持久化和完备异常处理的学生信息管理程序**。

### 功能要求
1. **`load_students(file_path)`**：
   - 尝试从 `file_path` 读取 JSON 数据。
   - **异常边界 1**：如果文件不存在（`FileNotFoundError`），友好提示并返回空列表 `[]`。
   - **异常边界 2**：如果文件是空的或 JSON 语法损坏（`json.JSONDecodeError`），打印包含错误行号/原因的提示，返回 `[]`（不要崩溃！）。
   - **异常边界 3**：如果 JSON 顶层结构不是列表（例如被人改成了一个数字或字典 `not isinstance(data, list)`），打印警告并返回 `[]`。
2. **`save_students(file_path, students)`**：
   - 将 `students` 以 `encoding="utf-8"`、`ensure_ascii=False`、`indent=2` 写入 `file_path`。
   - 捕获 `OSError` / `TypeError`，写入成功返回 `True`，失败打印原因并返回 `False`。
   - 使用 `finally` 记录/提示保存尝试已完成（体会 `finally` 执行时机）。
3. **学生信息管理（增、查、改成绩、删）+ 自动持久化**：
   - 程序启动时自动从 `students.json`（或选择从 `sample_students.json` 导入）加载已有数据。
   - **每次添加、修改成绩或删除学生成功后，立即调用 `save_students()` 持久化到文件**，确保哪怕用户直接关掉终端，最新改动也不会丢失。
   - 新增一个实用功能：**修改学生成绩（`update_student_score`）**，按学号更新成绩并保存。
   - 支持**导入示例数据**功能（从 `sample_students.json` 加载测试数据并合并/去重）。

### 必测异常与持久化场景（14:00–14:45 重点验收）
1. **首次运行（文件不存在）**：确认 `students.json` 不存在时启动不崩溃，添加一名学生后自动生成格式美观、中文不乱码的 `students.json`。
2. **重启验证持久化**：退出程序后重新运行 `python exercise.py`，刚才添加的学生仍在列表中！
3. **破坏 JSON 测试**：手动把 `students.json` 改成 `{broken json` 再运行程序，观察程序是否捕获 `json.JSONDecodeError` 并友好提示。
4. **非法类型测试**：手动把 `students.json` 改成 `{"hello": "world"}`（不是列表），观察程序能否识别结构非法。
5. **非数字成绩/重复学号测试**：验证用户输入异常时不会被写入脏数据。

---

## 常见坑与排错指南

1. **Windows 中文报错 `UnicodeDecodeError: 'gbk' codec can't decode byte ...`**
   - **原因**：调用 `open(path, "r")` 时忘记加 `encoding="utf-8"`。
   - **修复**：养成肌肉记忆——**只要写 `open()`，立刻写 `encoding="utf-8"`**。
2. **保存出来的 JSON 文件中文全变成 `\u5f20\u4e09`**
   - **原因**：`json.dump()` 默认 `ensure_ascii=True`。
   - **修复**：加上 `ensure_ascii=False, indent=2`。
3. **分不清 `json.load` 和 `json.loads` 报错 `AttributeError: 'str' object has no attribute 'read'`**
   - **原因**：把文件名字符串 `"data.json"` 直接传给了 `json.load("data.json")`！
   - **修复**：`json.load(f)` 接收的是 `open()` 打开后的文件对象 `f`；`json.loads(s)` 接收的是 JSON 格式字符串。
4. **打开空文件调用 `json.load(f)` 报 `json.JSONDecodeError`**
   - 空字符串 `""` 不是合法的 JSON（空列表 JSON 至少得是 `[]`）。因此捕获 `json.JSONDecodeError` 非常必要。
5. **相对路径踩坑：在项目根目录运行 `python week01-python-basics/day06-files-exceptions-json/exercise.py` 找不到 `sample_students.json`**
   - **修复**：使用 `Path(__file__).resolve().parent / "sample_students.json"`，无论你在哪个目录敲命令都能精准找到同目录文件！

---

## 自测问答（不看资料能讲出来才算过）

1. 使用 `with open(...) as f:` 相比手动 `f = open(...); f.close()` 好在哪里？
2. `json.load()` / `json.loads()` / `json.dump()` / `json.dumps()` 四个函数分别用于什么场景？
3. 在 `try / except / else / finally` 结构中，`else` 块什么时候执行？`finally` 块在 `try` 里已经执行了 `return` 时还会执行吗？
4. 为什么不推荐在业务代码里写一个笼统的 `except Exception: pass`？它会带来什么严重隐患？
5. 在 `json.dump()` 中，`ensure_ascii=False` 和 `indent=2` 这两个参数分别起什么作用？

---

## 延伸阅读

- Python 官方教程 - 第 7.2 节 读写文件 & JSON 保存结构化数据：<https://docs.python.org/zh-cn/3/tutorial/inputoutput.html#reading-and-writing-files>
- Python 官方教程 - 第 8 章 错误和异常：<https://docs.python.org/zh-cn/3/tutorial/errors.html>
- Python `pathlib` 官方文档：<https://docs.python.org/zh-cn/3/library/pathlib.html>
- CS50P Lecture 3 (Exceptions) & Lecture 6 (File I/O)：<https://cs50.harvard.edu/python/2022/notes/6/>
