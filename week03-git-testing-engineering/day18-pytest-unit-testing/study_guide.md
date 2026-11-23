# Day 18｜12 月 10 日：pytest 单元测试

## 学习目标（当天应掌握）

- 理解自动化单元测试（Unit Testing）的价值，掌握测试编写的 **AAA 模式**（Arrange-Act-Assert）。
- 熟练使用 `pytest` 发现、筛选并执行测试，读懂测试失败报告。
- 掌握核心测试技巧：普通断言（`assert`）、异常断言（`pytest.raises`）、夹具复用（`@pytest.fixture`）、内置临时目录（`tmp_path`）以及参数化测试（`@pytest.mark.parametrize`）。
- 能为任务管理器编写至少 10 个覆盖正常流程、边界条件与异常路径的有效测试用例。

---

## 今日时间表

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| 09:00–10:00 | 60 分钟 | 理解单元测试概念、测试用例设计思路（正常/边界/异常）与断言机制 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 120 分钟 | 学习 `pytest`、fixture、`pytest.raises`、`tmp_path` 与 `@pytest.mark.parametrize`，完成 `test_task_service.py` |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 为自己的 Task Manager 项目编写完整测试集（目标 >= 10 个有效用例）并全部跑绿 |
| 14:45–15:15 | 30 分钟 | 复盘测试覆盖场景，补漏边界用例，填写 `notes.md` 并 Commit |

---

## 核心知识精讲

### 1. 为什么不能只靠“手动运行 + 肉眼看 print”测试？

当你只有 30 行代码时，手动敲命令测试似乎很快；但一旦项目变成多模块工程，每次修改一个功能后：
- 你根本记不住之前有哪些边界情况（空标题、重复 ID、文件不存在、JSON 损坏）。
- 改好新 Bug 的同时，悄悄弄坏了旧功能（这叫**回归 Regression**）。

**单元测试（Unit Test）** 就是用代码去自动验证代码中最小独立单元（函数、方法、类）的行为是否符合预期。以后每次重构或加新功能，只需敲一行 `pytest`，1 秒钟就能给出明确的“全部通过”或“哪一行坏了”的反馈。

### 2. pytest 发现规则与 AAA 测试结构

先安装 pytest：`pip install pytest`。

pytest 自动发现测试遵循非常直观的命名约定：
- **测试文件**：以 `test_*.py` 或 `*_test.py` 命名。
- **测试函数**：以 `test_` 开头。
- **测试类**（可选）：以 `Test` 开头，且不要定义 `__init__`。

编写每个测试函数时，强烈推荐遵循 **AAA 三段式结构**：

```python
def calculate_discount(price: float, rate: float) -> float:
    if price < 0 or not (0 <= rate <= 1):
        raise ValueError("无效的价格或折扣率")
    return round(price * (1 - rate), 2)


def test_calculate_discount_normal():
    # Arrange（准备测试数据与前置条件）
    price = 100.0
    rate = 0.2

    # Act（执行被测行为）
    result = calculate_discount(price, rate)

    # Assert（验证结果是否符合预期）
    assert result == 80.0
```

> **pytest 的魔法**：只需要写 Python 原生的 `assert`，失败时 pytest 会自动展开表达式左右两边的值，精准指出差异，无需背诵 `assertEqual`、`assertTrue` 等繁琐方法名。

### 3. 测试异常：`pytest.raises`

高质量的测试不仅要测“传对参数能成功”，更要测“传错参数是否按约定抛出了正确的异常类型和提示信息”：

```python
import pytest


def test_calculate_discount_negative_price():
    # 只要 with 代码块里没有抛出 ValueError，这条测试就会失败！
    with pytest.raises(ValueError, match="无效的价格"):
        calculate_discount(-10.0, 0.2)
```

### 4. `@pytest.fixture`：复用测试前置准备与测试隔离

如果 10 个测试都需要先创建一个初始化好的 `TaskService`，把重复代码复制 10 遍既难维护又容易互相污染状态。`fixture` 专门用来提供**干净、可复用、每次测试独立重新构建**的测试数据或对象：

```python
import pytest


@pytest.fixture
def sample_users() -> list[dict[str, str]]:
    """每次测试函数执行前都会重新返回一个全新列表，互不污染。"""
    return [
        {"name": "Alice", "role": "dev"},
        {"name": "Bob", "role": "qa"},
    ]


def test_user_count(sample_users: list[dict[str, str]]) -> None:
    # 只需把 fixture 函数名作为参数名声明，pytest 会自动注入！
    assert len(sample_users) == 2


def test_add_user_does_not_affect_other_tests(sample_users: list[dict[str, str]]) -> None:
    sample_users.append({"name": "Charlie", "role": "pm"})
    assert len(sample_users) == 3
```

**极其好用的内置 Fixture：`tmp_path`**
测试文件读写（如保存/加载 `tasks.json`）时，**绝对不要**直接读写你项目根目录的真实数据文件！pytest 内置了一个叫 `tmp_path` 的 fixture（类型是 `pathlib.Path`），每次测试都会提供一个全新的临时文件夹，测完自动隔离：

```python
from pathlib import Path


def test_write_and_read_file(tmp_path: Path) -> None:
    data_file = tmp_path / "demo.txt"
    data_file.write_text("hello pytest", encoding="utf-8")
    assert data_file.read_text(encoding="utf-8") == "hello pytest"
```

### 5. `@pytest.mark.parametrize`：参数化测试

当你想用 5 组不同的输入（比如空字符串、纯空格、超长标题等）去验证同一个逻辑时，不要写 5 个几乎一模一样的测试函数，使用参数化装饰器即可自动展开成 5 个独立用例：

```python
import pytest


@pytest.mark.parametrize(
    "price, rate, expected",
    [
        (100.0, 0.0, 100.0),
        (100.0, 0.5, 50.0),
        (100.0, 1.0, 0.0),
        (99.9, 0.1, 89.91),
    ],
)
def test_calculate_discount_cases(price: float, rate: float, expected: float) -> None:
    assert calculate_discount(price, rate) == expected
```

### 6. pytest 常用命令行参数速查

```bash
# 运行当前目录下所有测试，并显示每个用例详细名称（-v = verbose）
pytest -v

# 只运行指定测试文件
pytest test_task_service.py -v

# 按关键字筛选运行（例如只跑函数名包含 delete 的测试）
pytest -k "delete" -v

# 遇到第一个失败立刻停止（排错时很实用）
pytest -x

# 允许在终端显示被测代码中的 print 输出
pytest -s
```

---

## 动手练习说明

本目录下为你准备了两个配套文件：

1. [task_service.py](./task_service.py)：一个结构清晰、带类型标注与自定义异常的任务管理服务模块（已实现大部分核心 CRUD 和持久化逻辑，并预留了 1 个 `search_tasks` 的 `# TODO` 供你体验 TDD）。
2. [test_task_service.py](./test_task_service.py)：pytest 测试脚手架，内含 1 个可直接跑通的示例测试和 10+ 个待实现的 `# TODO` 测试任务，涵盖：
   - 定义 `empty_service` 与 `populated_service` 两个 `@pytest.fixture`。
   - 测试新增、查询、按状态/优先级过滤、标记完成、删除等核心流程。
   - 使用 `pytest.raises` 测试不存在的任务 ID、非法标题、非法优先级、损坏 JSON 等异常场景。
   - 使用 `@pytest.mark.parametrize` 批量测试多组非法输入与状态流转。
   - 使用 `tmp_path` 测试 `save_to_json` / `load_from_json` 的完整读写往返。
   - 先在 `test_task_service.py` 写好 `search_tasks` 的测试（看到红灯），再回到 `task_service.py` 实现 `search_tasks`（看到绿灯）！

**运行验证命令**：
```bash
cd week03-git-testing-engineering/day18-pytest-unit-testing
pytest -v
```

---

## 常见坑与排错指南

1. **坑 1：运行 `pytest` 提示 `collected 0 items`**
   - **原因**：文件名没有以 `test_` 开头（比如叫 `unit_tests.py`），或者测试函数名没有以 `test_` 开头。
   - **解决**：统一使用 `test_<模块名>.py` 和 `def test_<行为>_<预期>():`。
2. **坑 2：运行 `pytest` 报 `ModuleNotFoundError: No module named 'src'` 或找不到同目录模块**
   - **原因**：直接执行 `pytest` 时，`sys.path` 里不一定包含当前工作目录。
   - **解决**：使用 `python -m pytest -v` 运行（会自动把当前目录加入 `sys.path`），或者在项目根目录配置 `pyproject.toml` 的 `[tool.pytest.ini_options] pythonpath = ["."]`。
3. **坑 3：多个测试之间互相影响（单独跑通过，一起跑就失败）**
   - **原因**：共用了全局变量、类属性，或者读写了同一个本地磁盘文件。
   - **解决**：所有状态都通过 function 级别的 `@pytest.fixture` 现造现用；所有文件 I/O 一律使用 `tmp_path`。
4. **坑 4：写了 `pytest.raises(Exception)` 范围太宽**
   - **隐患**：即使代码因为拼写错误抛了 `NameError` 或 `TypeError`，宽泛的 `Exception` 也会把它吃掉并误判“测试通过”！
   - **解决**：永远断言最具体的异常类（如 `pytest.raises(TaskNotFoundError)`），必要时加上 `match="..."` 校验错误消息。

---

## 自测问答（不看资料能讲出来才算过）

1. 什么是测试的 AAA 模式？为什么强调每个测试只验证一件明确的事情？
2. `@pytest.fixture` 是如何传递给测试函数的？它相比全局变量有什么优势？
3. 测试文件保存和读取功能时，为什么推荐使用 pytest 内置的 `tmp_path` 而不是项目里的 `tasks.json`？
4. 什么时候应该使用 `@pytest.mark.parametrize`？写出它的基本装饰器语法。
5. 设计一个功能的测试用例时，通常应该从哪三个维度（至少说出三类场景）思考覆盖率？

---

## 延伸阅读

- pytest 官方入门文档：https://docs.pytest.org/en/stable/getting-started.html
- pytest Fixtures 官方教程：https://docs.pytest.org/en/stable/how-to/fixtures.html
- pytest Parametrize 官方文档：https://docs.pytest.org/en/stable/how-to/parametrize.html
- pytest `tmp_path` 文档：https://docs.pytest.org/en/stable/how-to/tmp_path.html
