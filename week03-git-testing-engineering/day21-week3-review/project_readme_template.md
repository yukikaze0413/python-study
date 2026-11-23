# Task Manager CLI（项目 README 参考模板）

> 使用说明：将本模板复制到你的 Task Manager 仓库根目录并重命名为 `README.md`，把所有 `<!-- TODO: ... -->` 和尖括号占位符替换为你项目的真实内容与输出示例。

<!-- 一句话清晰概括项目定位与核心技术栈 -->
一个结构清晰、可测试、可维护的 Python 命令行任务管理器，基于 **Python 3.11+、Pydantic v2、logging 与 pytest** 构建，完整践行模块化分层、强类型校验、配置分离与自动化测试工程规范。

---

## 核心特性

- **完整任务生命周期管理**：支持任务的创建、查询、按状态/优先级筛选、关键词搜索、标记完成、删除与统计摘要。
- **Pydantic v2 数据校验**：对任务标题、优先级、标签及持久化快照进行严格运行时校验与自动清洗。
- **可靠 JSON 持久化**：采用原子替换写入机制，防止异常中断导致数据文件损坏。
- **规范日志与异常处理**：内置分层自定义异常与双路日志（终端 + `RotatingFileHandler` 滚动文件），拒绝 `print` 调试。
- **高覆盖率单元测试**：使用 `pytest`（`fixture`、`tmp_path`、`parametrize`、`pytest.raises`）覆盖核心流程与异常边界。

---

## 项目目录结构

<!-- TODO: 替换为你项目的实际目录结构 -->
```text
task-manager/
├── .env.example             # 环境变量配置模板
├── .gitignore               # Git 忽略规则
├── README.md                # 项目说明文档
├── requirements.txt         # 项目依赖清单
├── src/
│   └── task_manager/
│       ├── __init__.py
│       ├── config.py        # 环境变量与配置加载
│       ├── logger.py        # logging 日志初始化
│       ├── exceptions.py    # 自定义异常体系
│       ├── models.py        # Pydantic v2 数据模型
│       ├── storage.py       # JSON 持久化与原子写入
│       ├── service.py       # 核心业务服务层
│       └── cli.py           # 命令行入口
└── tests/
    ├── test_models.py       # 模型与校验测试
    └── test_service.py      # 业务逻辑与持久化测试
```

---

## 快速开始（Quick Start）

### 1. 环境要求
- Python 3.11 或以上版本

### 2. 克隆仓库与安装依赖

```bash
git clone https://github.com/<你的用户名>/<你的仓库名>.git
cd <你的仓库名>

# 创建并激活虚拟环境
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
# 复制示例配置为本地配置（Windows PowerShell 使用 Copy-Item .env.example .env）
cp .env.example .env
```

按需修改 `.env` 中的配置项（详见下方“环境变量说明”）。

### 4. 运行程序

<!-- TODO: 替换为你项目真实的启动命令 -->
```bash
python -m task_manager --help
```

---

## 使用示例

<!-- TODO: 粘贴你终端里真实跑通的命令与输出 -->
```bash
# 1. 新增任务
python -m task_manager add "完成第 3 周验收" --priority high --tags python,pytest

# 2. 查看任务列表
python -m task_manager list

# 3. 按状态或关键词筛选
python -m task_manager list --status todo

# 4. 标记任务完成
python -m task_manager done 1

# 5. 删除任务
python -m task_manager delete 1
```

示例输出：
```text
[OK] 已创建任务 #1: 完成第 3 周验收 (priority=high, tags=['python', 'pytest'])
```

---

## 运行自动化测试

```bash
python -m pytest -v
```

当前测试覆盖：
<!-- TODO: 填入你实际的测试数量与覆盖模块说明 -->
- 共 `XX` 个有效单元测试，覆盖模型校验、CRUD 业务流、状态流转、JSON 持久化往返与异常边界处理。

---

## 环境变量说明

| 变量名 | 默认值 | 说明 |
|---|---|---|
| `APP_NAME` | `TaskManager` | 应用名称 |
| `APP_ENV` | `development` | 运行环境（`development` / `production`） |
| `LOG_LEVEL` | `INFO` | 日志等级（`DEBUG` / `INFO` / `WARNING` / `ERROR` / `CRITICAL`） |
| `LOG_FILE` | `logs/task_manager.log` | 滚动日志文件输出路径 |
| `DATA_FILE` | `data/tasks.json` | 任务持久化 JSON 文件路径 |
| `MAX_TASKS` | `100` | 最大允许保存的任务总数 |

---

## 后续迭代计划

- [ ] 接入 FastAPI 将当前服务层暴露为 RESTful HTTP API（第 4 周）
- [ ] 将 JSON 文件存储升级为 PostgreSQL 关系型数据库（第 5 周）
