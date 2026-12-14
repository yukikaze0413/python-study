# 第 2 周：Python 进阶与工程基础

- **所属阶段**：第一阶段（Python 编程与工程基础）
- **学习周期**：2026.12.04—2026.12.11（Day 08 — Day 13，每周 5 天制）
- **本周目标**：从“会写 Python 代码”过渡到“能够组织 Python 项目”。

---

## 本周学习地图

本周承接第 1 周的命令行任务管理器，通过**面向对象编程、进阶语法、装饰器与上下文管理器、模块化与虚拟环境、异常设计与异步入门**，将单文件脚本逐步重构为结构清晰、可维护的多文件 Python 项目。

| 天数 | 日期 | 主题 | 学习指南 | 练习脚手架 | 每日笔记 |
|---|---|---|---|---|---|
| Day 08 | 12 月 4 日 | 面向对象编程基础（已完成） | [study_guide.md](./day08-oop-basics/study_guide.md) | [exercise.py](./day08-oop-basics/exercise.py) | [notes.md](./day08-oop-basics/notes.md) |
| Day 09 | 12 月 7 日 | 继承、组合与特殊方法（已完成） | [study_guide.md](./day09-inheritance-composition/study_guide.md) | [exercise.py](./day09-inheritance-composition/exercise.py) | [notes.md](./day09-inheritance-composition/notes.md) |
| Day 10 | 12 月 8 日 | Python 常用高级特性（已完成） | [study_guide.md](./day10-advanced-syntax/study_guide.md) | [exercise.py](./day10-advanced-syntax/exercise.py) / [sample.log](./day10-advanced-syntax/sample.log) | [notes.md](./day10-advanced-syntax/notes.md) |
| Day 11 | 12 月 9 日 | 装饰器与上下文管理器（已完成） | [study_guide.md](./day11-decorators-context-managers/study_guide.md) | [exercise.py](./day11-decorators-context-managers/exercise.py) | [notes.md](./day11-decorators-context-managers/notes.md) |
| Day 12 | 12 月 10 日 | 虚拟环境、多模块拆分与 logging / .env 配置（已完成） | [study_guide.md](./day12-venv-modules-logging/study_guide.md) | [.env.example](./day12-venv-modules-logging/.env.example) / [logging_config_exercise.py](./day12-venv-modules-logging/logging_config_exercise.py) / [main.py](./day12-venv-modules-logging/main.py) / [requirements.txt](./day12-venv-modules-logging/requirements.txt) / [task_app/](./day12-venv-modules-logging/task_app/) | [notes.md](./day12-venv-modules-logging/notes.md) |
| Day 13 | 12 月 11 日 | 自定义异常、异步编程入门与第 2 周验收（已完成） | [study_guide.md](./day13-exceptions-async-review/study_guide.md) | [exercise.py](./day13-exceptions-async-review/exercise.py) / [refactor_checklist.md](./day13-exceptions-async-review/refactor_checklist.md) / [week2_acceptance_exercise.py](./day13-exceptions-async-review/week2_acceptance_exercise.py) / [task_manager_v2/](./day13-exceptions-async-review/task_manager_v2/) | [notes.md](./day13-exceptions-async-review/notes.md) |

- 周五复盘表：[week_review.md](week_review.md)

---

## 推荐学习资料

- **Python 官方教程（英文/中文可切换）**：https://docs.python.org/3/tutorial/
  - 第 6 章 模块（Modules）：https://docs.python.org/3/tutorial/modules.html
  - 第 8 章 错误和异常（Errors and Exceptions）：https://docs.python.org/3/tutorial/errors.html
  - 第 9 章 类（Classes）：https://docs.python.org/3/tutorial/classes.html
  - 第 12 章 虚拟环境和包（Virtual Environments and Packages）：https://docs.python.org/3/tutorial/venv.html
- **Python `asyncio` 官方文档**：https://docs.python.org/3/library/asyncio.html
- **Python `contextlib` 文档**：https://docs.python.org/3/library/contextlib.html
- **Python `functools` 文档**：https://docs.python.org/3/library/functools.html

---

## 本周验收标准

周五（Day 13）对照以下清单逐项检查，未达标前不要盲目跳过：

- [x] 能创建结构清晰的 Python 项目。
- [x] 能使用类、模块、虚拟环境。
- [x] 能读懂基础异步代码。
- [x] 任务管理器不再是单文件脚本。

---

## 每日执行提醒

1. **先独立写，再借助 AI 审查和排错**：每天的 `exercise.py` 只提供结构和 `# TODO` 提示，请先自己完成实现。
2. **保持每天至少一次 Git Commit**：用清晰的提交信息记录每天的演进（例如 `feat(day08): refactor task manager with OOP`）。
3. **每日结束填好 `notes.md`**：把踩过的坑和报错原因沉淀下来，比刷两小时视频更有价值。
