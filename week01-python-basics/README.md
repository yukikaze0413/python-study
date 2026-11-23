# 第 1 周：Python 基础语法

- **所属阶段**：第一阶段（Python 编程基础）
- **学习日期**：2026.11.23 — 2026.11.29
- **本周目标**：能够独立编写简单的 Python 程序，理解变量、数据类型、条件、循环、函数和常用容器，并能使用文件与 JSON 保存数据。

---

## 推荐学习资料

- **CS50P — Introduction to Programming with Python**（Harvard 免费入门课）：<https://cs50.harvard.edu/python/>
- **Python 3 官方教程（中文版）**：<https://docs.python.org/zh-cn/3/tutorial/>
- **Python 3 官方内置函数文档**：<https://docs.python.org/zh-cn/3/library/functions.html>
- **Python 3 官方 `json` 模块文档**：<https://docs.python.org/zh-cn/3/library/json.html>

---

## 每日学习安排

| 天数 | 日期 | 主题 | 学习指南 | 动手练习 | 每日笔记 |
|---|---|---|---|---|---|
| Day 1 | 11 月 23 日 | Python 环境、变量与基本输入输出 | [study_guide.md](./day01-env-io/study_guide.md) | [exercise.py](./day01-env-io/exercise.py) | [notes.md](./day01-env-io/notes.md) |
| Day 2 | 11 月 24 日 | 字符串与运算符 | [study_guide.md](./day02-strings-operators/study_guide.md) | [exercise.py](./day02-strings-operators/exercise.py) | [notes.md](./day02-strings-operators/notes.md) |
| Day 3 | 11 月 25 日 | 条件判断与循环 | [study_guide.md](./day03-conditionals-loops/study_guide.md) | [exercise.py](./day03-conditionals-loops/exercise.py) | [notes.md](./day03-conditionals-loops/notes.md) |
| Day 4 | 11 月 26 日 | 列表、元组、字典与集合 | [study_guide.md](./day04-data-structures/study_guide.md) | [exercise.py](./day04-data-structures/exercise.py) | [notes.md](./day04-data-structures/notes.md) |
| Day 5 | 11 月 27 日 | 函数与代码复用 | [study_guide.md](./day05-functions-scope/study_guide.md) | [exercise.py](./day05-functions-scope/exercise.py) | [notes.md](./day05-functions-scope/notes.md) |
| Day 6 | 11 月 28 日 | 文件操作、异常与 JSON | [study_guide.md](./day06-files-exceptions-json/study_guide.md) | [exercise.py](./day06-files-exceptions-json/exercise.py) · [sample_students.json](./day06-files-exceptions-json/sample_students.json) | [notes.md](./day06-files-exceptions-json/notes.md) |
| Day 7 | 11 月 29 日 | 第一周复盘与验收（命令行任务管理器） | [study_guide.md](./day07-week1-review/study_guide.md) | [exercise.py](./day07-week1-review/exercise.py) | [notes.md](./day07-week1-review/notes.md) |

---

## 本周验收标准

周日（11 月 29 日）完成复盘时逐项自查，并在 [week_review.md](./week_review.md) 中填写记录：

- [ ] 能独立编写 100 行左右的 Python 小程序。
- [ ] 能熟练使用函数、列表、字典和文件操作。
- [ ] 能不看教程，独立完成一个可以保存数据的命令行任务管理器（支持添加、查询、标记完成/删除、JSON 持久化）。
- [ ] 每天至少完成 1 次规范的 Git Commit，并填写当天的 `notes.md`。
- [ ] 能对着自己的代码解释清楚每个函数的输入、输出、数据流与异常边界。

---

## 学习提醒

1. **先独立写，再看提示或问 AI**：每个 `exercise.py` 都只提供了框架和 `# TODO:` 提示。遇到卡壳先思考 10–15 分钟，查官方文档，再向 AI 求助解释原理。
2. **每天必须跑通代码**：在终端中亲自运行 `python exercise.py`，测试正常输入和错误输入。
3. **不要跳关**：如果第 1 周的循环、字典和函数还写不顺手，第 2 周面向对象和第 4 周后端开发会非常吃力。周日复盘时务必把薄弱点补齐。
