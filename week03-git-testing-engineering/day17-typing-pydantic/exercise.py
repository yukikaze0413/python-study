"""Day 17 动手练习：Python 类型标注与 Pydantic v2 数据建模。

运行方式：
    pip install pydantic
    python exercise.py

练习要求：
1. 先阅读本文件所有 docstring 与 TODO，独立实现每个函数和模型，不要直接跳过边界条件。
2. 所有函数参数与返回值均需具备清晰、准确的 Type Hints。
3. 运行 `python exercise.py` 验证底部的自测脚本，确保所有检查项通过。
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal, Optional, Union

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)

# =============================================================================
# Part 1：Python 类型标注练习
# =============================================================================


def normalize_tag(tag: str) -> str:
    """清洗单个标签：去除首尾空白并转为小写。

    # TODO: 实现标签清洗逻辑。
    """
    raise NotImplementedError("请完成 normalize_tag")


def parse_task_id(raw_id: Union[int, str]) -> Optional[int]:
    """尝试把整数或数字字符串解析为正整数任务 ID；无法解析或 <= 0 时返回 None。

    示例：
        parse_task_id(5) -> 5
        parse_task_id(" 12 ") -> 12
        parse_task_id("-3") -> None
        parse_task_id("abc") -> None

    # TODO: 实现解析逻辑。
    # 提示：注意 bool 是 int 的子类（isinstance(True, int) 为 True），最好排除 bool！
    """
    raise NotImplementedError("请完成 parse_task_id")


def count_tasks_by_priority(priorities: list[str]) -> dict[str, int]:
    """统计每个优先级出现的次数，返回字典，例如 {'high': 2, 'low': 1}。

    # TODO: 实现统计逻辑。
    """
    raise NotImplementedError("请完成 count_tasks_by_priority")


# =============================================================================
# Part 2：Pydantic v2 任务数据模型
# =============================================================================

PriorityLevel = Literal["low", "medium", "high"]
TaskStatus = Literal["todo", "in_progress", "done"]


class TaskCreate(BaseModel):
    """创建任务时的外部输入模型。

    字段要求：
    - title: str，必填，去除首尾空白后长度必须在 1~100 之间（不能是纯空白）。
    - description: Optional[str]，默认 None，最大长度 500。
    - priority: PriorityLevel，默认 "medium"（仅允许 "low" / "medium" / "high"）。
    - tags: list[str]，默认空列表（使用 default_factory=list）。
      校验要求：每个标签先去空白转小写，忽略空标签，并去重（保持原顺序）。
    - due_date: Optional[date]，默认 None（可接收 "2026-12-31" 字符串自动解析为 date）。

    # TODO: 补全字段定义与 @field_validator。
    # 提示：
    # 1. 使用 Field(..., min_length=1, max_length=100, description=...)
    # 2. 对 title 写 @field_validator("title")，strip 后如果为空 raise ValueError(...)
    # 3. 对 tags 写 @field_validator("tags")，清洗并去重
    """

    model_config = ConfigDict(str_strip_whitespace=False)

    # TODO: 在下方替换占位 pass，定义完整字段与校验器
    title: str = Field(..., description="任务标题")
    description: Optional[str] = Field(default=None, max_length=500)
    priority: PriorityLevel = Field(default="medium")
    tags: list[str] = Field(default_factory=list)
    due_date: Optional[date] = Field(default=None)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        # TODO: 去除首尾空白；若结果为空或长度超过 100 则抛出 ValueError
        raise NotImplementedError("请完成 TaskCreate.validate_title")

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str]) -> list[str]:
        # TODO: 清洗每个 tag（去空白、小写）、过滤空串、保序去重
        raise NotImplementedError("请完成 TaskCreate.validate_tags")


class Task(TaskCreate):
    """完整任务实体模型（继承自 TaskCreate，复用其字段与校验逻辑）。

    新增字段要求：
    - id: int，必填且必须 >= 1（使用 Field(..., ge=1)）。
    - status: TaskStatus，默认 "todo"。
    - created_at: datetime，默认当前时间（Field(default_factory=datetime.now)）。
    - completed_at: Optional[datetime]，默认 None。

    跨字段业务校验要求（使用 @model_validator(mode="after")）：
    - 如果 status == "done" 且 completed_at 为 None，自动把 completed_at 设为 datetime.now()。
    - 如果 status != "done" 且 completed_at 不为 None，抛出 ValueError（未完成任务不应有完成时间）。

    # TODO: 配置 model_config（开启 validate_assignment=True）并完成 @model_validator。
    """

    model_config = ConfigDict(validate_assignment=True)

    id: int = Field(..., ge=1, description="任务唯一自增 ID")
    status: TaskStatus = Field(default="todo")
    created_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = Field(default=None)

    @model_validator(mode="after")
    def sync_completed_at(self) -> Task:
        # TODO: 实现 status 与 completed_at 的一致性规则，并返回 self
        raise NotImplementedError("请完成 Task.sync_completed_at")


class TaskStorePayload(BaseModel):
    """用于持久化整个任务列表的容器模型。

    字段：
    - version: str，默认 "1.0"
    - tasks: list[Task]，默认空列表
    """

    version: str = Field(default="1.0")
    tasks: list[Task] = Field(default_factory=list)


# =============================================================================
# Part 3：序列化与安全反序列化函数
# =============================================================================


def dump_tasks_json(tasks: list[Task]) -> str:
    """将 Task 列表包装为 TaskStorePayload 并序列化为带缩进的 JSON 字符串。

    # TODO: 使用 TaskStorePayload 和 model_dump_json(indent=2) 实现。
    """
    raise NotImplementedError("请完成 dump_tasks_json")


def load_tasks_json(raw_json: str) -> list[Task]:
    """从 JSON 字符串反序列化并校验还原出 list[Task]。

    要求：
    - 使用 TaskStorePayload.model_validate_json(raw_json)
    - 如果 raw_json 不合法，直接让 ValidationError 向上抛出（或由调用方捕获）。

    # TODO: 实现反序列化逻辑。
    """
    raise NotImplementedError("请完成 load_tasks_json")


# =============================================================================
# 自测入口：完成上面的 TODO 后运行 `python exercise.py` 验证
# =============================================================================


def _run_self_checks() -> None:
    print("开始运行 Day 17 自测...")

    # 1. 测试 Part 1
    assert normalize_tag("  Python ") == "python"
    assert parse_task_id(7) == 7
    assert parse_task_id(" 42 ") == 42
    assert parse_task_id(0) is None
    assert parse_task_id("-1") is None
    assert parse_task_id("abc") is None
    assert parse_task_id(True) is None
    assert count_tasks_by_priority(["high", "low", "high"]) == {"high": 2, "low": 1}
    print("[PASS] Part 1 类型标注函数测试通过")

    # 2. 测试 Part 2：合法创建与清洗
    task_in = TaskCreate(
        title="  完成 Pydantic 练习  ",
        priority="high",
        tags=["  Python ", "python", "", "  Agent  "],
        due_date="2026-12-13",  # type: ignore[arg-type]
    )
    assert task_in.title == "完成 Pydantic 练习"
    assert task_in.tags == ["python", "agent"]
    assert task_in.due_date == date(2026, 12, 13)

    # 3. 测试 Part 2：非法输入应触发 ValidationError
    for bad_kwargs in [
        {"title": "   "},
        {"title": "正常标题", "priority": "urgent"},
        {"title": "x" * 101},
    ]:
        try:
            TaskCreate(**bad_kwargs)  # type: ignore[arg-type]
        except ValidationError:
            pass
        else:
            raise AssertionError(f"预期抛出 ValidationError，但通过了: {bad_kwargs}")

    # 4. 测试 Task 实体与跨字段校验
    t1 = Task(id=1, title="写单元测试", status="done")
    assert t1.completed_at is not None

    try:
        Task(id=2, title="未完成却带完成时间", status="todo", completed_at=datetime.now())
    except ValidationError:
        pass
    else:
        raise AssertionError("未完成任务带 completed_at 应该抛出 ValidationError")

    print("[PASS] Part 2 Pydantic 模型与校验测试通过")

    # 5. 测试 Part 3：序列化与反序列化往返
    t2 = Task(id=2, title="学习 pytest", priority="low", tags=["Test", "pytest"])
    json_text = dump_tasks_json([t1, t2])
    restored = load_tasks_json(json_text)
    assert len(restored) == 2
    assert restored[0].id == 1 and restored[0].status == "done"
    assert restored[1].tags == ["test", "pytest"]
    print("[PASS] Part 3 JSON 序列化与反序列化往返测试通过")

    # 6. 顺便看看自动生成的 JSON Schema（第 6 周 LLM Function Calling 会用到！）
    schema = TaskCreate.model_json_schema()
    assert "properties" in schema and "title" in schema["properties"]
    print("[PASS] JSON Schema 导出成功，属性字段：", list(schema["properties"].keys()))
    print("\n恭喜！Day 17 全部自测项通过！")


if __name__ == "__main__":
    _run_self_checks()
