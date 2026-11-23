# Day 14｜12 月 6 日：第二周复盘与验收

## 当天应掌握（本周验收标准）

- 能创建结构清晰的 Python 项目。
- 能使用类、模块、虚拟环境。
- 能读懂基础异步代码。
- **任务管理器不再是单文件脚本**（具备清晰的多文件结构、异常处理、装饰器/上下文管理或异步扩展，以及稳定的 JSON 数据持久化）。

---

## 今日学习时间表

| 时间 | 时长 | 任务 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 复习本周核心知识：OOP（类/继承/组合/特殊方法）、高级语法、装饰器与 `with`、模块与 `venv`、异常与异步 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 2 小时 | 独立重构多文件版任务管理器（参考下方目录蓝图与 `refactor_checklist.md`） |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 全面检查运行流程、异常边界和数据持久化（运行 `exercise.py` 验收脚本） |
| 14:45–15:15 | 30 分钟 | 整理项目 README、补齐本周笔记，填写 `../week_review.md` 并完成本周最终 Git Commit |

---

## 核心知识精讲：第二周知识全景串讲

经过这一周的刻意练习，你已经完成了从“能写脚本”到“能组织 Python 项目”的第一次关键跃迁。今天不引入新概念，而是把 Day 8–13 的 6 块拼图组装成一套完整的工程思维：

```text
第 2 周能力地图
 ├── Day 8–9  面向对象设计  ──► 用 User / Task / TaskManager 封装状态与行为，优先使用组合
 ├── Day 10   进阶语法工具  ──► 用推导式、lambda、yield 生成器写出简洁且省内存的代码
 ├── Day 11   切面与资源管理 ──► 用装饰器复用横切逻辑（计时/日志/重试），用 with 安全管理资源
 ├── Day 12   项目工程结构  ──► 按职责拆分模块与包，用 venv + requirements.txt 隔离依赖
 └── Day 13   健壮性与并发  ──► 用自定义异常表达业务错误，用 async/await 应对高并发 I/O
```

### 多文件任务管理器推荐架构（Day 14 重构蓝图）

建议你在 `day14-week2-review/` 下新建一个独立子项目文件夹（例如 `task_manager_v2/`），将本周全部所学自然地融入其中：

```text
task_manager_v2/
├── task_manager/
│   ├── __init__.py       # 统一对外导出核心类和异常
│   ├── exceptions.py     # 自定义异常：TaskAppError, TaskNotFoundError, InvalidTaskError, StorageError
│   ├── models.py         # User, Task, UrgentTask（继承 + 特殊方法 __str__/__repr__）
│   ├── storage.py        # JSON 持久化（使用 with 安全读写 + 异常处理）
│   ├── manager.py        # TaskManager（组合 User/Task + 委托 storage + 使用 @timer 装饰器可选）
│   └── utils.py          # 计时装饰器 @timer 或异步模拟通知协程（可选加分项）
├── main.py               # 清晰简洁的 CLI 入口（统一捕获 TaskAppError，展示友好提示）
├── requirements.txt      # 依赖清单
└── README.md             # 写清楚项目结构、虚拟环境启动步骤与功能说明
```

> **核心检验标准**：
> - 任何模块之间都**没有循环导入**（依赖关系为 `main.py` → `manager.py` → `models.py` / `storage.py` → `exceptions.py`）。
> - `models.py`、`manager.py`、`storage.py` 内部**不直接写 `input()`**，错误通过抛出自定义异常交给 `main.py` 处理。
> - 关闭程序再重新打开，历史任务不会丢失，且新增任务的 ID 不会和旧任务重复。

---

## 动手练习说明

今天的任务分三步完成：

1. **按清单独立重构**：打开 [refactor_checklist.md](refactor_checklist.md)，按照里面的架构清单、功能清单和边界测试清单，独立搭建你的多文件任务管理器 `task_manager_v2/`（建议在独立 `.venv` 中验证）。
2. **编写并运行验收脚本**：打开 [exercise.py](exercise.py)，将你的多文件项目接入验收测试函数，验证：
   - CRUD 完整闭环（新增普通/紧急任务、查看、筛选、完成、删除）
   - 异常健壮性（空标题、非法优先级、不存在的 ID、损坏的 JSON 文件）
   - 持久化重启恢复（新建第二个 `TaskManager` 实例读取同一份文件）
   - 基础异步能力复核（能够读懂并运行脚本里的异步批量提醒模拟）
3. **文档与周复盘收尾**：
   - 为你的 `task_manager_v2/` 写一份简洁专业的 `README.md`（包含项目结构、环境安装、运行方式）。
   - 填完今日的 [notes.md](notes.md) 和本周的 [../week_review.md](../week_review.md)。

### 运行验收脚手架

```powershell
python exercise.py
```

---

## 常见坑与排错指南

1. **重构时把所有代码先删光，结果改到一半跑不起来心态崩了**
   - 解决：**小步渐进式重构**！先拆出 `exceptions.py` 和 `storage.py` 跑通测试，再拆 `models.py` 和 `manager.py`，每走稳一步就 `git commit` 一次。

2. **在 `main.py` 之外的业务模块里写满 `print()` 和 `input()`**
   - 后果：业务逻辑和命令行界面死死绑在一起，下周学 `pytest` 做自动化单元测试时会非常难测！
   - 解决：业务方法只接收参数、返回数据或抛出异常；把 `input()` 和菜单打印都留在 `main.py`。

3. **JSON 持久化时忘记处理 `UrgentTask` 的 `deadline` 字段**
   - 症状：保存再重启后，紧急任务退化成了普通 `Task`，或者 `from_dict()` 报 `KeyError: 'deadline'`。
   - 解决：在 `to_dict()` 中增加一个 `"type": "urgent"` / `"type": "normal"` 字段（或根据 `"deadline"` 是否存在），在 `from_dict()` 中据此还原对应的类。

4. **把 `.venv/` 或临时生成的 `tasks.json` 测试垃圾文件一起提交到 Git**
   - 解决：提交前永远先执行 `git status` 检查变更文件列表！

---

## 自测问答（第 2 周终极面试模拟题）

不看任何笔记，试着大声讲出以下 5 个问题的答案（每题 1–2 分钟）：

1. 请介绍一下你重构后的多文件任务管理器的目录结构，每个文件分别负责什么职责？为什么这样拆？
2. 面向对象编程中，封装、继承、组合、多态在你的项目里分别是怎么体现的？
3. 解释一下 Python 中生成器（`yield`）、装饰器（`@decorator`）和上下文管理器（`with`）各自解决什么工程问题？
4. 如果别人从 GitHub 克隆了你的 Python 项目，怎么保证在他电脑上能用完全一致的依赖跑起来？
5. 什么是同步和异步？为什么后续开发 FastAPI 接口和 AI Agent（调用多个外部工具和 LLM API）时需要异步编程？

---

## 延伸阅读

- Python Packaging User Guide（项目结构参考）：https://packaging.python.org/en/latest/
- 第 3 周预告：下周我们将进入 **Git 协作、类型注解（Type Hints）、`pytest` 单元测试、日志与配置管理**，为你第 4 周正式上手 FastAPI 后端做最后冲刺！
