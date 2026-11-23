"""Day 18 动手练习：为 TaskService 编写 pytest 单元测试。

运行方式（在 day18-pytest-unit-testing 目录下执行）：
    python -m pytest -v

练习目标：
1. 完成下方所有的 Fixture 和测试用例 TODO，使最终有效测试用例数量 >= 10 个且全部通过！
2. 遵循 AAA（Arrange / Act / Assert）结构，保持每个测试相互独立。
3. 最后一个任务为迷你 TDD：先写好 `test_search_tasks_*` 测试用例，再回到 `task_service.py` 实现 `search_tasks`。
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
    """提供一个预置 3 条任务的 TaskService 实例，供查询/过滤/统计测试复用。

    建议预置数据（也可以按你的偏好调整，但要保证下面相关测试一致）：
    1. title="学习 pytest", priority="high", tags=["python", "testing"]（默认 todo）
    2. title="整理 Git 仓库", priority="medium", tags=["git"]（标记为 done）
    3. title="阅读 Pydantic 文档", priority="low", tags=["python", "docs"]（默认 todo）

    # TODO: 创建 TaskService，添加 3 条任务并将其中 1 条标记为完成，最后返回该 service。
    """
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

    # TODO: 连续调用 add_task 两次，断言两条任务的 id 分别为 1 和 2，且 list_tasks 长度为 2。
    """
    raise NotImplementedError("请完成 test_add_multiple_tasks_increments_id")


def test_complete_task_sets_status_and_completed_at(empty_service: TaskService) -> None:
    """验证完成任务后状态变为 done、记录 completed_at，且重复完成保持幂等。

    # TODO:
    # 1. 添加 1 条任务并调用 complete_task。
    # 2. 断言 status == "done" 且 completed_at is not None。
    # 3. 再次调用 complete_task，断言 completed_at 没有被篡改（保持一致）。
    """
    raise NotImplementedError("请完成 test_complete_task_sets_status_and_completed_at")


def test_delete_task_removes_from_service(populated_service: TaskService) -> None:
    """验证删除任务后返回被删对象，且再次获取该 ID 会抛出 TaskNotFoundError。

    # TODO: 使用 populated_service 删除一条存在的任务，验证返回值、剩余数量以及再次 get_task 报错。
    """
    raise NotImplementedError("请完成 test_delete_task_removes_from_service")


def test_list_tasks_filters_by_status_and_priority(populated_service: TaskService) -> None:
    """验证按 status 和 priority 单独及组合筛选任务的结果正确。

    # TODO: 分别测试只按 status 过滤、只按 priority 过滤、同时按 status + priority 过滤。
    """
    raise NotImplementedError("请完成 test_list_tasks_filters_by_status_and_priority")


def test_get_stats_counts_accurately(populated_service: TaskService) -> None:
    """验证 get_stats 返回准确的 total / todo / done 计数。

    # TODO: 断言 populated_service.get_stats() 符合预期。
    """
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
    """使用参数化测试验证空标题、纯空白标题、超长标题均会抛出 InvalidTaskError。

    # TODO: 使用 with pytest.raises(InvalidTaskError): 验证 add_task(bad_title) 抛出异常。
    """
    raise NotImplementedError("请完成 test_add_task_rejects_invalid_title")


@pytest.mark.parametrize("bad_priority", ["urgent", "HIGH", "", "p0"])
def test_add_task_rejects_invalid_priority(empty_service: TaskService, bad_priority: str) -> None:
    """验证非法优先级会抛出 InvalidTaskError。

    # TODO: 使用 pytest.raises(InvalidTaskError, match="不支持的优先级") 断言异常。
    """
    raise NotImplementedError("请完成 test_add_task_rejects_invalid_priority")


def test_operations_on_missing_task_raise_not_found(empty_service: TaskService) -> None:
    """验证 get_task / complete_task / delete_task 传入不存在 ID 时均抛出 TaskNotFoundError。

    # TODO: 依次断言三个方法在 task_id=999 时都抛出 TaskNotFoundError。
    """
    raise NotImplementedError("请完成 test_operations_on_missing_task_raise_not_found")


# =============================================================================
# Part 4：使用内置 tmp_path Fixture 测试 JSON 文件持久化
# =============================================================================


def test_save_and_load_json_roundtrip(
    populated_service: TaskService,
    tmp_path: Path,
) -> None:
    """验证 save_to_json 后，新 TaskService 调用 load_from_json 能完整还原数据与自增 ID。

    # TODO:
    # 1. 指定 file_path = tmp_path / "tasks.json"
    # 2. 调用 populated_service.save_to_json(file_path) 并断言文件存在
    # 3. 新建一个 restored = TaskService()，调用 restored.load_from_json(file_path)
    # 4. 断言加载条数、任务标题/状态一致，且 restored 再新增任务时不会与旧 ID 冲突！
    """
    raise NotImplementedError("请完成 test_save_and_load_json_roundtrip")


def test_load_from_corrupted_or_missing_json_raises_error(
    empty_service: TaskService,
    tmp_path: Path,
) -> None:
    """验证加载不存在的文件或损坏的 JSON 文件时抛出 InvalidTaskError。

    # TODO:
    # 1. 传入 tmp_path / "nonexistent.json"，断言抛出 InvalidTaskError
    # 2. 创建一个内容为 "{not valid json" 的文件，传入 load_from_json，断言抛出 InvalidTaskError
    """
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
    """验证 search_tasks 的关键词搜索行为。

    # TODO: 调用 populated_service.search_tasks(keyword) 并断言返回数量与预期一致。
    # 提示：写完这条测试先跑一次 pytest 看红灯，再去 task_service.py 实现 search_tasks 让它变绿！
    """
    raise NotImplementedError("请完成 test_search_tasks，再去实现 TaskService.search_tasks")
