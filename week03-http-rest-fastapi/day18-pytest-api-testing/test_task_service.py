"""Day 18（第 3 周）动手练习：使用 `pytest` 为 `TaskService` 编写规范单元测试。

学习目标 / 业务背景：
    没有自动化测试的代码不敢重构。本练习带你系统掌握 Python 工程界最核心的测试框架 `pytest`：
    1. 用 `@pytest.fixture` 复用并隔离测试前置数据（`empty_service`、`populated_service`）；
    2. 遵循 AAA（Arrange 准备 / Act 执行 / Assert 断言）模式组织高可读性用例；
    3. 用 `@pytest.mark.parametrize` 一份测试代码批量覆盖多组边界输入；
    4. 用 `pytest.raises(..., match=...)` 精确验证异常类型与错误信息；
    5. 用内置 `tmp_path` Fixture 安全测试文件持久化，不污染仓库目录；
    6. 亲手完成一次迷你 TDD 循环（Red -> Green -> Refactor）。

前置依赖与运行方式（Windows PowerShell，在 day18-pytest-api-testing 目录执行）：
    1. 安装 pytest：
       pip install pytest
    2. 运行本测试文件（推荐先只跑本文件，避免还未完成的 `test_api.py` 干扰）：
       python -m pytest -v test_task_service.py
    3. 仅运行匹配关键词的单个测试（如调试 TDD）：
       python -m pytest -v test_task_service.py -k "search_tasks"

任务清单：
    Part 1：实现 `populated_service` Fixture（预置 3 条任务并将 1 条标记完成）。
    Part 2：完成 5 个核心 CRUD / 筛选 / 统计测试函数。
    Part 3：完成 2 个参数化异常测试 + 1 个缺失 ID 异常测试。
    Part 4：完成 2 个基于 `tmp_path` 的 JSON 持久化与损坏文件测试。
    Part 5：完成 `test_search_tasks`（红灯），再回到 `task_service.py` 实现 `search_tasks`（变绿）。

核心工具与函数参数速查（API Reference）：
    1. @pytest.fixture(scope: str = "function", autouse: bool = False)
       - 参数：`scope="function"`（默认）表示每个测试函数都会获得全新的 Fixture 实例，彻底杜绝测试间状态串扰！
       - 用法：在测试函数参数列表中写上与 Fixture 同名的形参（如 `populated_service: TaskService`），pytest 自动注入。

    2. @pytest.mark.parametrize(argnames: str | Sequence[str], argvalues: Iterable, *, ids=None)
       - 参数：
         - `argnames`：参数名字符串（单个如 `"bad_title"`，多个用逗号分隔如 `"keyword, expected_count"`）；
         - `argvalues`：参数值列表（多参数时每项为元组，例如 `[("python", 2), ("PYTEST", 1)]`）。
       - 效果：每组数据独立生成一个测试用例并在 `-v` 输出中分别报告通过/失败。

    3. pytest.raises(expected_exception: type[BaseException] | tuple, *, match: str | Pattern | None = None)
       - 用法：作为上下文管理器使用：
         ```python
         with pytest.raises(InvalidTaskError, match="不支持的优先级") as exc_info:
             empty_service.add_task("合法标题", priority=bad_priority)
         ```
       - 参数：`match` 使用正则表达式匹配 `str(exc_info.value)`，不仅验证抛了指定异常类型，还确保报错原因正确。
       - 注意：每个 `with pytest.raises(...)` 块内只放**一条**会抛异常的调用！不要把 3 次调用塞进同一个 `with` 块（第一条抛异常后，后面两条根本不会执行！）。

    4. 内置 Fixture `tmp_path: pathlib.Path`
       - 作用：pytest 为每次测试自动创建的独立临时目录对象，测试结束后自动托管清理。
       - 常用写法：`file_path = tmp_path / "tasks.json"`、`bad_file.write_text("{not valid json", encoding="utf-8")`。

    5. pytest 原生 `assert` 断言与常用 CLI 选项
       - 直接使用 Python 内置 `assert expr`（pytest 会自动重写 AST，失败时打印左右两侧详细 diff，无需 `unittest` 的 `assertEqual`）。
       - `-v`（详细模式显示每条用例名）、`-x`（遇到第一个失败立刻停止）、`-k expr`（按名称筛选）、`--tb=short`（精简堆栈）。
"""

from __future__ import annotations

from pathlib import Path

import pytest

from task_service import (
    InvalidTaskError,
    TaskNotFoundError,
    TaskService,
)

# =============================================================================
# Part 1：Fixtures（测试夹具）
# =============================================================================


@pytest.fixture
def empty_service() -> TaskService:
    """提供一个全新的空 TaskService 实例。"""
    return TaskService()


@pytest.fixture
def populated_service() -> TaskService:
    """提供一个预置 3 条任务的 `TaskService` 实例，供查询/过滤/统计/搜索测试复用。

    Returns:
        TaskService: 已预置 3 条典型任务（2 条 `todo` + 1 条 `done`）的独立服务实例。

    实现步骤与边界条件:
        建议预置以下 3 条数据（注意与 `test_search_tasks` 的参数化期望数量严格对齐）：
        1. `title="学习 pytest"`, `priority="high"`, `tags=["python", "testing"]`（保持 `todo`）
        2. `title="整理 Git 仓库"`, `priority="medium"`, `tags=["git"]`（调用 `complete_task` 标记为 `done`）
        3. `title="阅读 Pydantic 文档"`, `priority="low"`, `tags=["python", "docs"]`（保持 `todo`）
        最后返回该 `service` 实例。
    """
    # TODO: 创建 TaskService，添加 3 条任务并将其中 1 条标记为完成，最后返回该 service。
    raise NotImplementedError("请完成 populated_service fixture")


# =============================================================================
# Part 2：基础功能测试（第 1 条作为参考示例已提供）
# =============================================================================


def test_add_task_example(empty_service: TaskService) -> None:
    """示例测试：验证正常新增任务时的字段清洗、默认值与自增 ID。"""
    # Arrange & Act
    task = empty_service.add_task(
        title="  完成 Day 18 练习  ",
        priority="high",
        tags=["  Python ", "python", "", "PyTest"],
    )

    # Assert
    assert task.id == 1
    assert task.title == "完成 Day 18 练习"
    assert task.priority == "high"
    assert task.status == "todo"
    assert task.tags == ["python", "pytest"]
    assert task.completed_at is None


def test_add_multiple_tasks_increments_id(empty_service: TaskService) -> None:
    """验证连续添加任务时 ID 自动递增且互不覆盖。

    Args:
        empty_service (TaskService): pytest 注入的空服务实例。

    实现步骤与边界条件:
        1. Act：连续调用 `empty_service.add_task(...)` 两次得到 `t1`、`t2`。
        2. Assert：断言 `t1.id == 1`、`t2.id == 2`，且 `len(empty_service.list_tasks()) == 2`。
    """
    # TODO: 连续调用 add_task 两次，断言两条任务的 id 分别为 1 和 2，且 list_tasks 长度为 2。
    raise NotImplementedError("请完成 test_add_multiple_tasks_increments_id")


def test_complete_task_sets_status_and_completed_at(empty_service: TaskService) -> None:
    """验证完成任务后状态变为 `done`、记录 `completed_at`，且重复完成保持幂等。

    Args:
        empty_service (TaskService): pytest 注入的空服务实例。

    实现步骤与边界条件:
        1. Arrange：添加 1 条任务获取 `task`。
        2. Act 1：调用 `first = empty_service.complete_task(task.id)`，
           断言 `first.status == "done"` 且 `first.completed_at is not None`，记录 `first_ts = first.completed_at`。
        3. Act 2：再次调用 `second = empty_service.complete_task(task.id)`，
           断言 `second.completed_at == first_ts`（验证幂等不覆写）。
    """
    # TODO: 实现完成任务与重复完成幂等性断言
    raise NotImplementedError("请完成 test_complete_task_sets_status_and_completed_at")


def test_delete_task_removes_from_service(populated_service: TaskService) -> None:
    """验证删除任务后返回被删对象，且再次获取该 ID 会抛出 `TaskNotFoundError`。

    Args:
        populated_service (TaskService): pytest 注入的预置 3 条任务的服务实例。

    实现步骤与边界条件:
        1. Act：调用 `deleted = populated_service.delete_task(1)`。
        2. Assert：断言 `deleted.id == 1`、`len(populated_service.list_tasks()) == 2`。
        3. Assert 异常：使用 `with pytest.raises(TaskNotFoundError): populated_service.get_task(1)`。
    """
    # TODO: 使用 populated_service 删除一条存在的任务，验证返回值、剩余数量以及再次 get_task 报错。
    raise NotImplementedError("请完成 test_delete_task_removes_from_service")


def test_list_tasks_filters_by_status_and_priority(populated_service: TaskService) -> None:
    """验证按 `status` 和 `priority` 单独及组合筛选任务的结果正确。

    Args:
        populated_service (TaskService): pytest 注入的预置 3 条任务的服务实例。

    实现步骤与边界条件:
        1. 单独按 `status="todo"` 与 `status="done"` 过滤，验证返回数量与每项 `.status`。
        2. 单独按 `priority="high"` 过滤，验证返回数量与 `.priority`。
        3. 组合按 `status="todo", priority="low"` 过滤（以及无匹配组合如 `status="done", priority="high"` 返回 `[]`）。
    """
    # TODO: 分别测试只按 status 过滤、只按 priority 过滤、同时按 status + priority 过滤。
    raise NotImplementedError("请完成 test_list_tasks_filters_by_status_and_priority")


def test_get_stats_counts_accurately(populated_service: TaskService) -> None:
    """验证 `get_stats()` 返回准确的 `total` / `todo` / `done` 计数。

    Args:
        populated_service (TaskService): pytest 注入的预置 3 条任务的服务实例。

    实现步骤与边界条件:
        1. 调用 `stats = populated_service.get_stats()`。
        2. 断言 `stats == {"total": 3, "todo": 2, "done": 1}`（与你在 `populated_service` 中预置的数据一致）。
    """
    # TODO: 断言 populated_service.get_stats() 符合预期。
    raise NotImplementedError("请完成 test_get_stats_counts_accurately")


# =============================================================================
# Part 3：参数化测试（@pytest.mark.parametrize）与异常断言（pytest.raises）
# =============================================================================


@pytest.mark.parametrize(
    "bad_title",
    [
        "",
        "   ",
        "\t\n",
        "a" * 101,
    ],
)
def test_add_task_rejects_invalid_title(empty_service: TaskService, bad_title: str) -> None:
    """使用参数化测试验证空标题、纯空白标题、超长标题均会抛出 `InvalidTaskError`。

    Args:
        empty_service (TaskService): pytest 注入的空服务实例。
        bad_title (str): 参数化注入的非法标题用例。

    实现步骤与边界条件:
        1. 使用 `with pytest.raises(InvalidTaskError): empty_service.add_task(bad_title)`。
    """
    # TODO: 使用 with pytest.raises(InvalidTaskError): 验证 add_task(bad_title) 抛出异常。
    raise NotImplementedError("请完成 test_add_task_rejects_invalid_title")


@pytest.mark.parametrize("bad_priority", ["urgent", "HIGH", "", "p0"])
def test_add_task_rejects_invalid_priority(empty_service: TaskService, bad_priority: str) -> None:
    """验证非法优先级会抛出带指定提示信息的 `InvalidTaskError`。

    Args:
        empty_service (TaskService): pytest 注入的空服务实例。
        bad_priority (str): 参数化注入的非法优先级字符串。

    实现步骤与边界条件:
        1. 使用 `with pytest.raises(InvalidTaskError, match="不支持的优先级"):` 调用
           `empty_service.add_task("合法标题", priority=bad_priority)`（注意可用 `# type: ignore[arg-type]`）。
    """
    # TODO: 使用 pytest.raises(InvalidTaskError, match="不支持的优先级") 断言异常。
    raise NotImplementedError("请完成 test_add_task_rejects_invalid_priority")


def test_operations_on_missing_task_raise_not_found(empty_service: TaskService) -> None:
    """验证 `get_task` / `complete_task` / `delete_task` 传入不存在 ID 时均抛出 `TaskNotFoundError`。

    Args:
        empty_service (TaskService): pytest 注入的空服务实例。

    实现步骤与边界条件:
        1. **务必使用 3 个独立的 `with pytest.raises(TaskNotFoundError):` 语句块**，
           分别调用 `get_task(999)`、`complete_task(999)`、`delete_task(999)`！
           （切勿把 3 条调用放进同一个 `with` 块，否则第一条抛错后其余两条根本不会被测到！）
    """
    # TODO: 依次断言三个方法在 task_id=999 时都抛出 TaskNotFoundError。
    raise NotImplementedError("请完成 test_operations_on_missing_task_raise_not_found")


# =============================================================================
# Part 4：使用内置 tmp_path Fixture 测试 JSON 文件持久化
# =============================================================================


def test_save_and_load_json_roundtrip(
    populated_service: TaskService,
    tmp_path: Path,
) -> None:
    """验证 `save_to_json` 后，新 `TaskService` 调用 `load_from_json` 能完整还原数据与自增 ID。

    Args:
        populated_service (TaskService): pytest 注入的预置任务服务实例。
        tmp_path (Path): pytest 内置临时目录 `Path` Fixture。

    实现步骤与边界条件:
        1. 构造 `file_path = tmp_path / "tasks.json"`。
        2. 调用 `populated_service.save_to_json(file_path)` 并断言 `file_path.exists()`。
        3. 新建 `restored = TaskService()`，调用 `loaded_count = restored.load_from_json(file_path)`。
        4. 断言 `loaded_count == 3`、还原后的任务列表与原服务内容一致；
           再调用 `new_task = restored.add_task("持久化后新增")`，断言 `new_task.id == 4`（不与旧 ID 冲突！）。
    """
    # TODO: 实现 JSON 保存 -> 新实例加载 -> 数据一致性与新 ID 不冲突断言
    raise NotImplementedError("请完成 test_save_and_load_json_roundtrip")


def test_load_from_corrupted_or_missing_json_raises_error(
    empty_service: TaskService,
    tmp_path: Path,
) -> None:
    """验证加载不存在的文件或损坏的 JSON 文件时均抛出 `InvalidTaskError`。

    Args:
        empty_service (TaskService): pytest 注入的空服务实例。
        tmp_path (Path): pytest 内置临时目录 `Path` Fixture。

    实现步骤与边界条件:
        1. 对不存在路径 `tmp_path / "nonexistent.json"`，用 `pytest.raises(InvalidTaskError)` 断言 `load_from_json` 报错。
        2. 写入损坏文件：`bad_file = tmp_path / "bad.json"; bad_file.write_text("{not valid json", encoding="utf-8")`，
           再用 `pytest.raises(InvalidTaskError)` 断言 `load_from_json(bad_file)` 报错。
    """
    # TODO: 分别断言缺失文件和损坏 JSON 文件都会抛出 InvalidTaskError
    raise NotImplementedError("请完成 test_load_from_corrupted_or_missing_json_raises_error")


# =============================================================================
# Part 5：迷你 TDD 练习 —— 先写测试，再去 task_service.py 实现 search_tasks
# =============================================================================


@pytest.mark.parametrize(
    "keyword, expected_count",
    [
        ("python", 2),   # 匹配标签或标题（忽略大小写）
        ("PYTEST", 1),   # 大小写不敏感
        ("   ", 0),      # 纯空白关键词返回空列表
        ("不存在的词", 0),
    ],
)
def test_search_tasks(
    populated_service: TaskService,
    keyword: str,
    expected_count: int,
) -> None:
    """验证 `search_tasks` 的关键词搜索行为（大小写不敏感、标题/标签双匹配、纯空白返回空列表）。

    Args:
        populated_service (TaskService): pytest 注入的预置任务服务实例。
        keyword (str): 参数化注入的搜索关键词。
        expected_count (int): 预期命中的任务条数。

    实现步骤与边界条件:
        1. 调用 `results = populated_service.search_tasks(keyword)`。
        2. 断言 `len(results) == expected_count`（并可额外断言返回结果按 `id` 升序排列）。
        3. TDD 流程：写完本测试后先运行 `python -m pytest -v test_task_service.py -k search_tasks` 观察红灯，
           再回到 `task_service.py` 实现 `TaskService.search_tasks` 使测试变绿！
    """
    # TODO: 调用 populated_service.search_tasks(keyword) 并断言返回数量与预期一致。
    raise NotImplementedError("请完成 test_search_tasks，再去实现 TaskService.search_tasks")
