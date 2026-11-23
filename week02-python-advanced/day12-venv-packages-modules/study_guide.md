# Day 12｜12 月 4 日：虚拟环境、包管理与模块

## 当天应掌握

- 能把单文件 Python 脚本合理拆分成多个模块与包（`__init__.py`、`import`）。
- 能在项目目录中独立创建并激活虚拟环境（`venv`）。
- 能使用 `pip` 安装第三方包，并用 `requirements.txt` 管理项目依赖。
- 理解清晰的项目目录结构，为后续 FastAPI 与 Agent 项目打好工程地基。

---

## 今日学习时间表

| 时间 | 时长 | 任务 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 学习模块与包、`import` 查找机制、`__init__.py` |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 2 小时 | 学习 `venv`、`pip`、`requirements.txt` 与标准项目目录结构 |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 将任务管理器拆分为 `task_app/` 多模块包，并在独立虚拟环境中运行 |
| 14:45–15:15 | 30 分钟 | 总结项目依赖管理方法，填写 `notes.md`，完成今日 Git Commit（切记不要提交 `.venv`！） |

---

## 核心知识精讲

### 1. 模块（Module）与包（Package）

当代码超过两三百行时，把数据模型、文件读写、命令行交互全塞进一个 `.py` 文件会越来越难维护。Python 用**模块**和**包**来组织多文件项目：

- **模块（Module）**：任意一个 `.py` 文件（例如 `models.py`、`storage.py`）。
- **包（Package）**：包含多个模块的文件夹，通常内部放一个 `__init__.py` 文件来标识这是一个 Python 包，并控制对外暴露的接口。

#### `__init__.py` 的两个主要作用

1. 明确告诉 Python 和开发工具：“这个目录是一个包”。
2. 简化外部导入路径。例如在 `task_app/__init__.py` 里写了：
   ```python
   from .models import Task, TaskManager
   from .storage import load_tasks, save_tasks
   ```
   那么外面的 `main.py` 就可以直接写 `from task_app import Task, TaskManager`，而不用每次都写冗长的 `from task_app.models import Task`。

#### `import` 常见写法与 `__name__ == "__main__"`

```python
# 1. 导入整个模块
import json

# 2. 导入模块中的指定类/函数（项目内最常用）
from task_app.models import Task

# 3. 包内部模块互相导入：相对导入（推荐在包内使用）
from .storage import load_tasks, save_tasks
```

> **`if __name__ == "__main__":` 为什么如此重要？**
> 当一个 `.py` 文件被**直接运行**时，`__name__` 的值是 `"__main__"`；
> 当它被别的文件 **`import` 导入**时，`__name__` 是它的模块名（如 `"task_app.models"`）。
> 把测试代码或程序入口放进 `if __name__ == "__main__":`，才能避免一被 `import` 就意外执行一大堆打印和交互代码！

---

### 2. 虚拟环境（`venv`）：每个项目一套独立 Python 环境

#### 为什么绝对不要把所有包都装在全局 Python 里？

假设项目 A 需要 `pydantic==1.10`，而项目 B（比如你的 Agent 项目）需要 `pydantic==2.9`。如果全装在全局系统环境里，装了 B 就会把 A 搞崩！

**虚拟环境（Virtual Environment）**为每个项目创建一个完全隔离的依赖文件夹（通常命名为 `.venv`），互不干扰。

#### Windows（PowerShell）实操命令

在项目目录（如 `day12-venv-packages-modules`）下执行：

```powershell
# 1. 创建名为 .venv 的虚拟环境
python -m venv .venv

# 2. 激活虚拟环境（Windows PowerShell）
.\.venv\Scripts\Activate.ps1
# 激活成功后，终端提示符最前面会出现 (.venv)

# 如果 PowerShell 提示“禁止运行脚本”，执行下面这行一次即可：
# Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# 3. 确认当前使用的是虚拟环境里的 python 与 pip
Get-Command python
pip --version

# 4. 退出虚拟环境
deactivate
```

*(macOS / Linux 激活命令为：`source .venv/bin/activate`)*

---

### 3. `pip` 与 `requirements.txt` 依赖管理

激活虚拟环境后，所有 `pip install` 都会只安装到 `.venv` 内部：

```powershell
# 安装指定第三方包（例如今天可以安装 colorama 或 rich 来美化终端输出）
pip install colorama

# 查看当前虚拟环境已安装的包
pip list

# 将依赖清单导出到 requirements.txt
pip freeze > requirements.txt

# 换一台电脑 / 新建环境后，一键还原所有依赖
pip install -r requirements.txt
```

> **重要工程习惯**：
> - `requirements.txt` **要提交到 Git**，让别人（或部署服务器）能一键复现环境。
> - `.venv/` 文件夹**绝对不要提交到 Git**（体积大、且跟操作系统绑定），确保仓库根目录 `.gitignore` 中包含 `.venv/`。

---

### 4. 清晰的小型 Python 项目目录结构

今天的任务管理器按职责拆分为如下结构：

```text
day12-venv-packages-modules/
├── task_app/             # 核心业务包（Package）
│   ├── __init__.py       # 包初始化与公共导出
│   ├── models.py         # 数据模型与核心管理逻辑（Task, TaskManager）
│   └── storage.py        # 数据持久化模块（JSON 读写）
├── main.py               # 程序唯一启动入口（CLI 交互与自测）
├── requirements.txt      # 第三方依赖清单
└── .venv/                # 本地虚拟环境（自己创建，勿提交到 Git！）
```

职责分离（Separation of Concerns）的好处：以后第 5 周把 JSON 存储换成 PostgreSQL 数据库时，你只需要改 `storage.py`，几乎不用动 `models.py` 和 `main.py`！

---

## 动手练习说明

本目录已经搭建好标准的多模块包脚手架，请依次补全以下文件并完成虚拟环境演练：

### 第一步：完成多模块代码拆分

1. **[task_app/storage.py](task_app/storage.py)**：
   - 实现 `load_tasks_data(filepath)`：读取 JSON 文件并返回字典列表（文件不存在或损坏时安全返回 `[]`）。
   - 实现 `save_tasks_data(filepath, tasks_data)`：将字典列表以 UTF-8、缩进 2 格的 JSON 格式写入文件（若父目录不存在可自动创建）。
2. **[task_app/models.py](task_app/models.py)**：
   - 实现 `Task` 类（`to_dict`、`from_dict`、`mark_done`、`__str__`、`__repr__`）。
   - 实现 `TaskManager` 类，**通过导入 `.storage` 的 `load_tasks_data` 和 `save_tasks_data` 完成持久化**，不再在 `models.py` 里直接操作 `open()` 和 `json.dump()`！
3. **[task_app/__init__.py](task_app/__init__.py)**：
   - 导出 `Task`、`TaskManager`、`load_tasks_data`、`save_tasks_data` 以及 `__all__`。
4. **[main.py](main.py)**：
   - 作为程序入口，从 `task_app` 导入类，运行多模块集成自测与命令行菜单。

### 第二步：独立虚拟环境与依赖管理演练

在 `day12-venv-packages-modules` 目录下：
1. 执行 `python -m venv .venv` 创建独立虚拟环境并激活。
2. 执行 `pip install -r requirements.txt` 安装体验包（如 `colorama`，或根据你的需要安装 `rich` 并更新 `requirements.txt`）。
3. 在虚拟环境中运行 `python main.py` 验证多模块导入、自测和 CLI 全部正常工作。
4. 用 `git status` 检查，确认 `.venv/` 没有被追踪。

---

## 常见坑与排错指南

1. **报错 `ModuleNotFoundError: No module named 'task_app'`**
   - 原因：没有在包含 `task_app/` 的父目录（即 `day12-venv-packages-modules`）下运行命令，或者直接运行了子目录里的 `python task_app/models.py`。
   - 解决：始终在项目根目录运行 `python main.py`，或者使用模块方式运行 `python -m task_app.models`。

2. **直接运行包内文件报 `ImportError: attempted relative import with no known parent package`**
   - 原因：文件里写了相对导入 `from .storage import ...`，却用 `python task_app/models.py` 当作独立脚本运行。
   - 解决：包内模块应该由外层入口 `main.py` 导入，或用 `python -m task_app.models` 运行。

3. **忘记激活 `.venv` 就执行 `pip install`**
   - 症状：装完包以后在 VS Code 切换解释器到 `.venv` 时仍然提示 `ModuleNotFoundError`。
   - 解决：安装前先看终端最左侧有没有 `(.venv)` 标识；在 VS Code 中按 `Ctrl+Shift+P` → `Python: Select Interpreter` 选中当前项目的 `.venv`。

4. **循环导入（Circular Import）**
   - 症状：`models.py` 导入 `storage.py`，同时 `storage.py` 又在顶部导入 `models.py`，导致 `ImportError: cannot import name ... from partially initialized module`。
   - 解决：保持单向依赖！例如本练习中 `storage.py` 只处理纯字典/JSON，**不依赖 `models.py`**，由 `models.py` 单向依赖 `storage.py`。

---

## 自测问答（不看资料能讲出来才算过）

1. 模块（Module）和包（Package）的区别是什么？`__init__.py` 有什么作用？
2. 为什么实际开发每个项目都要单独建虚拟环境 `venv`？`requirements.txt` 解决什么问题？
3. 为什么不应该把 `.venv/` 提交到 Git 仓库？
4. 什么是循环导入？在今天的 `models.py` 和 `storage.py` 中，我们是通过什么设计避免循环导入的？
5. 在一个 Python 文件里，直接运行它和被别人 `import` 它，有什么本质区别？`if __name__ == "__main__":` 起到什么作用？

---

## 延伸阅读

- Python 官方教程 - 第 6 章 模块：https://docs.python.org/3/tutorial/modules.html
- Python 官方教程 - 第 12 章 虚拟环境和包：https://docs.python.org/3/tutorial/venv.html
- pip 用户指南（Requirements Files）：https://pip.pypa.io/en/stable/user_guide/#requirements-files
