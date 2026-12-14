# 多文件命令行任务管理器 V2（`task_manager_v2`）

第 2 周（Python 进阶与工程基础）结项重构项目。将原本单文件脚本拆分为职责清晰、依赖单向、可独立测试的多文件 Python 包，完整融合了 **面向对象（封装/继承/组合/多态）、自定义异常与异常链、装饰器、上下文管理器、生成器、虚拟环境与 `asyncio` 异步并发**。

---

## 目录结构与模块职责

```text
task_manager_v2/
├── task_manager/
│   ├── __init__.py       # 统一对外导出核心类、异常与工具（__all__）
│   ├── exceptions.py     # 自定义业务异常层级：TaskAppError / TaskNotFoundError / InvalidTaskError / StorageError
│   ├── models.py         # 领域模型：User、Task、UrgentTask（继承、特殊方法与 JSON 序列化）
│   ├── storage.py        # 数据持久化：UTF-8 JSON 安全读写与异常链封装（raise ... from err）
│   ├── manager.py        # 核心服务：TaskManager（组合 User/Task、委托 storage、过滤排序、优雅降级）
│   └── utils.py          # 工程工具：@timer 装饰器、OperationTimer 上下文管理器、生成器与 asyncio 并发提醒
├── main.py               # 简洁 CLI 入口（仅负责终端交互与顶层 TaskAppError 捕获）
├── requirements.txt      # 项目依赖清单
└── README.md             # 项目说明文档
```

### 模块依赖关系（严格单向，无循环导入）

```text
main.py
  └── task_manager/__init__.py
        └── manager.py
              ├── models.py  ──► exceptions.py
              ├── storage.py ──► exceptions.py
              ├── utils.py
              └── exceptions.py
```

- 业务模块（`models.py` / `manager.py` / `storage.py` / `utils.py`）**不含任何 `input()` 或终端菜单逻辑**，方便第 3 周直接接入 `pytest` 单元测试与 FastAPI 接口层。

---

## 核心特性

1. **面向对象与多态持久化**：
   - `TaskManager` 组合管理 `User` 与 `Task` / `UrgentTask`；
   - `UrgentTask` 继承 `Task` 并扩展 `deadline`，在 `to_dict()` 中写入 `"type": "urgent"`，重启加载时通过 `Task.from_dict()` 自动还原为 `UrgentTask`，不会退化为普通任务。
2. **分层自定义异常与容错降级**：
   - 空标题、非法优先级、空截止时间、非数字 ID 统一抛出 `InvalidTaskError`；
   - 查询/完成/删除不存在的任务 ID 抛出携带 `task_id` 的 `TaskNotFoundError`；
   - 底层 JSON 文件损坏时 `storage.py` 通过 `raise StorageError(...) from err` 保留根因，`TaskManager.load()` 记录日志并优雅降级为空列表，不产生未捕获堆栈。
3. **进阶语法与工程工具**：
   - 列表/字典推导式 + `lambda` 按优先级降序排序；
   - `@timer` 装饰器统计 `load()`/`save()` 耗时，`OperationTimer` 上下文管理器统计 CLI 操作耗时；
   - `iter_pending_tasks()` 与 `iter_task_lines()` 使用 `yield` 惰性产出任务；
   - `send_pending_reminders()` 使用 `asyncio.gather()` 并发发送多条未完成任务提醒。

---

## 快速开始（Windows PowerShell）

在 `task_manager_v2/` 目录下执行：

```powershell
# 1. 创建独立虚拟环境
python -m venv .venv

# 2. 激活虚拟环境
.\.venv\Scripts\Activate.ps1

# 3. 安装依赖（核心运行零第三方依赖，requirements.txt 留作扩展约定）
pip install -r requirements.txt

# 4. 启动命令行任务管理器（默认读写同目录下的 tasks_v2.json）
python main.py

# 可选：指定自定义数据文件路径
python main.py --data-file .\my_tasks.json
```

---

## 功能菜单说明

| 选项 | 功能 | 说明 |
|---|---|---|
| `1` | 新增普通任务 | 支持标题、优先级（`low`/`medium`/`high`）与可选负责人 |
| `2` | 新增紧急任务 | 额外支持截止时间 `deadline`，重启后完整保留 |
| `3` | 查看全部任务 | 按优先级（高→中→低）与 ID 排序展示 |
| `4` | 仅看未完成 | 仅列出尚未完成的任务 |
| `5` | 筛选任务 | 支持按关键词（不区分大小写）和优先级组合过滤 |
| `6` | 完成任务 | 输入任务 ID 标记完成并自动持久化 |
| `7` | 删除任务 | 删除指定任务（不回退自增 ID，避免冲突） |
| `8` | 异步批量提醒 | 使用 `asyncio.gather()` 并发为所有未完成任务发送提醒 |
| `9` | 任务统计 | 汇总总数、已完成、未完成、紧急数及各优先级分布 |
| `0` | 退出 | 安全退出程序 |

---

## 运行自动化验收测试

在上级目录 `day13-exceptions-async-review/` 中运行：

```powershell
# 运行 Day 13 异常与同步/异步对比实验
python exercise.py

# 运行第 2 周综合验收测试（涵盖 CRUD、持久化重启、异常边界、损坏 JSON 容错、异步并发）
python week2_acceptance_exercise.py
```
