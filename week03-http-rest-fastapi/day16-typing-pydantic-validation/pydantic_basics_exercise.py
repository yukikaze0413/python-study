"""Day 16（第 3 周）动手练习：Python 类型标注（Type Hints）与 Pydantic v2 数据建模。

学习目标 / 业务背景：
    现代 FastAPI 后端与 AI Agent 结构化输出（Function Calling / Structured Outputs）都高度依赖
    Python 类型标注 + Pydantic v2：
    1. 用准确的类型提示（`Union`、`Optional`、`Literal`、`list[T]`、`dict[K, V]`）清晰声明契约；
    2. 用 `BaseModel`、`Field`、`@field_validator`、`@model_validator` 实现单字段清洗与跨字段业务一致性校验；
    3. 掌握 Pydantic v2 的标准 JSON 序列化（`model_dump_json`）、反序列化（`model_validate_json`）与自动导出 JSON Schema（`model_json_schema`）。

前置依赖与运行方式（Windows PowerShell，在 day16-typing-pydantic-validation 目录执行）：
    1. 安装 Pydantic v2：
       pip install "pydantic>=2.0"
    2. 完成本文件全部 TODO 后运行自测：
       python pydantic_basics_exercise.py

任务清单：
    Part 1（Python 类型标注基础函数）：
        1. 实现 `normalize_tag(tag)`、`parse_task_id(raw_id)`、`count_tasks_by_priority(priorities)`。
    Part 2（Pydantic v2 任务模型与自定义校验器）：
        2. 补全 `TaskCreate` 的 `validate_title` 与 `validate_tags` 字段校验器（及完整 `Field` 约束）。
        3. 补全 `Task` 的跨字段模型校验器 `sync_completed_at`。
    Part 3（JSON 序列化与安全反序列化）：
        4. 实现 `dump_tasks_json(tasks)` 与 `load_tasks_json(raw_json)`。

核心工具与函数参数速查（API Reference）：
    1. typing 类型注解：Union / Optional / Literal
       - `Union[int, str]`（或 Python 3.10+ `int | str`）：允许多种候选类型之一。
       - `Optional[int]`：等价于 `Union[int, None]`，表示值可为 `int` 或 `None`。
       - `Literal["low", "medium", "high"]`：限定字面量枚举集合，Pydantic 会自动拒绝集合外的任意值。

    2. pydantic.BaseModel 常用方法（v2 命名，注意不要与旧版 v1 的 `.dict()`/`.parse_raw()` 混淆！）
       - `instance.model_dump(*, mode='python', exclude_unset=False, exclude_none=False) -> dict[str, Any]`
       - `instance.model_dump_json(*, indent: int | None = None, ...) -> str`：直接序列化为 JSON 字符串（自动处理 `date`/`datetime`）。
       - `Model.model_validate(obj: Any) -> Model`：从字典/对象校验并构建模型实例。
       - `Model.model_validate_json(json_data: str | bytes) -> Model`：直接从 JSON 字符串解析并校验。
       - `Model.model_json_schema() -> dict[str, Any]`：导出标准 JSON Schema（后续 LLM Tool Calling 参数定义直接复用！）。

    3. pydantic.ConfigDict(...)
       - `str_strip_whitespace: bool = False`：为 `True` 时自动去除所有 `str` 字段首尾空格（本练习 `TaskCreate` 设为 `False`，让你手动写 `validate_title` 体会自定义校验器）。
       - `validate_assignment: bool = False`：为 `True` 时，实例创建后修改属性（如 `task.status = "done"`）也会重新触发字段与模型校验！
       - `extra: Literal['ignore', 'allow', 'forbid'] = 'ignore'`：控制未定义额外字段的处理策略。

    4. pydantic.Field(default=..., *, default_factory=..., ge=None, le=None, min_length=None, max_length=None, description=None)
       - `...`（Ellipsis）表示必填字段。
       - `default_factory`：传入无参可调用对象（如 `list`、`datetime.now`），**切勿写 `tags: list[str] = []` 或 `created_at: datetime = datetime.now()`**（会导致所有实例共享同一可变列表或固定为导入时刻时间！）。
       - `ge=1`（greater than or equal）：数值必须 `>= 1`；`max_length=500`：字符串/列表最大长度。

    5. @pydantic.field_validator(*fields: str, mode: Literal['before', 'after'] = 'after')
       - 用法：必须搭配 `@classmethod`，签名 `def validate_xxx(cls, value: T) -> T:`。
       - 规则：校验通过必须**返回清洗后的值**；校验失败抛出 `ValueError("说明")`（Pydantic 自动包装为 `ValidationError`）。

    6. @pydantic.model_validator(mode: Literal['before', 'after'])
       - 用法：`mode="after"` 时为普通实例方法 `def sync_xxx(self) -> Self:`，在所有单字段校验通过后执行。
       - 规则：可以同时访问多个字段（如 `self.status` 与 `self.completed_at`），校验/修正后必须 `return self`；冲突时抛出 `ValueError`。

    7. pydantic.ValidationError
       - 触发时机：任何字段类型不符、约束越界或校验器抛出 `ValueError` 时统一抛出。
       - 常用方法：`exc.error_count() -> int`、`exc.errors() -> list[ErrorDetails]`。

    8. 常见 Python 边界坑点
       - `isinstance(True, int)` 在 Python 中为 `True`（`bool` 继承自 `int`）！校验整数 ID 时必须先排除 `isinstance(raw_id, bool)`。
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

    Args:
        tag (str): 原始标签字符串，例如 `"  Python "`。

    Returns:
        str: 清洗后的小写标签字符串，例如 `"python"`；若输入为纯空白则返回 `""`。

    实现步骤与边界条件:
        1. 调用 `tag.strip().lower()` 并返回结果。
    """
    return tag.strip().lower()


def parse_task_id(raw_id: Union[int, str]) -> Optional[int]:
    """尝试把整数或数字字符串解析为正整数任务 ID；无法解析或 <= 0 时返回 `None`。

    Args:
        raw_id (Union[int, str]): 原始任务 ID 输入（如 `5`、`" 12 "`、`"-3"`、`"abc"`、`True`）。

    Returns:
        Optional[int]: 合法正整数（`>= 1`）时返回 `int`，否则返回 `None`。

    示例：
        - `parse_task_id(5)` -> `5`
        - `parse_task_id(" 12 ")` -> `12`
        - `parse_task_id(0)` -> `None`
        - `parse_task_id("-3")` -> `None`
        - `parse_task_id("abc")` -> `None`
        - `parse_task_id(True)` -> `None`

    实现步骤与边界条件:
        1. **首先排除布尔值**：若 `isinstance(raw_id, bool)`，直接返回 `None`（因为 `bool` 是 `int` 子类！）。
        2. 若 `isinstance(raw_id, int)`，判断 `raw_id > 0` 返回 `raw_id` 否则 `None`。
        3. 若 `isinstance(raw_id, str)`，先 `.strip()`，尝试 `int(...)`（捕获 `ValueError` 返回 `None`），再判断是否 `> 0`。
        4. 其他意外类型统一返回 `None`。
    """
    if isinstance(raw_id, bool):
        return None
    if isinstance(raw_id, int):
        return raw_id if raw_id > 0 else None
    if isinstance(raw_id, str):
        try:
            parsed = int(raw_id.strip())
        except ValueError:
            return None
        return parsed if parsed > 0 else None
    return None


def count_tasks_by_priority(priorities: list[str]) -> dict[str, int]:
    """统计每个优先级在列表中出现的次数。

    Args:
        priorities (list[str]): 优先级字符串列表，例如 `["high", "low", "high"]`。

    Returns:
        dict[str, int]: 计数映射字典，例如 `{"high": 2, "low": 1}`；输入为空列表时返回 `{}`。

    实现步骤与边界条件:
        1. 初始化空字典 `counts: dict[str, int] = {}`。
        2. 遍历 `priorities`，用 `counts[p] = counts.get(p, 0) + 1`（或使用 `collections.Counter` 后转 `dict`）累加统计。
    """
    counts: dict[str, int] = {}
    for priority in priorities:
        counts[priority] = counts.get(priority, 0) + 1
    return counts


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

    title: str = Field(..., min_length=1, max_length=100, description="任务标题")
    description: Optional[str] = Field(default=None, max_length=500, description="任务详细描述")
    priority: PriorityLevel = Field(default="medium", description="任务优先级")
    tags: list[str] = Field(default_factory=list, description="任务标签列表")
    due_date: Optional[date] = Field(default=None, description="任务截止日期")

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        """清洗并校验任务标题长度。

        Args:
            value (str): 外部传入的原始标题字符串。

        Returns:
            str: 去除首尾空白后的合法标题（长度 1~100）。

        Raises:
            ValueError: 当去除首尾空白后为空字符串，或长度超过 100 时抛出（Pydantic 自动包装为 `ValidationError`）。

        实现步骤与边界条件:
            1. `cleaned = value.strip()`。
            2. 若 `not cleaned`，抛出 `ValueError("任务标题不能为空")`。
            3. 若 `len(cleaned) > 100`，抛出 `ValueError("任务标题长度不能超过 100")`。
            4. 返回 `cleaned`。
        """
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("任务标题不能为空")
        if len(cleaned) > 100:
            raise ValueError("任务标题长度不能超过 100")
        return cleaned

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str]) -> list[str]:
        """清洗标签列表：去空白、转小写、过滤空标签并保持原顺序去重。

        Args:
            value (list[str]): 外部传入的原始标签列表，例如 `["  Python ", "python", "", "  Agent  "]`。

        Returns:
            list[str]: 清洗去重后的保序列表，例如 `["python", "agent"]`。

        实现步骤与边界条件:
            1. 可复用 Part 1 的 `normalize_tag(tag)` 对每个元素清洗。
            2. 跳过空字符串（清洗后 `""` 不保留）。
            3. 保序去重（不要用 `list(set(...))`，会打乱顺序！可用 `seen` 集合或 `list(dict.fromkeys(...))`）。
        """
        cleaned = [tag for item in value if (tag := normalize_tag(item))]
        return list(dict.fromkeys(cleaned))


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
        """跨字段一致性校验：同步 `status` 与 `completed_at` 的业务规则。

        Returns:
            Task: 校验并可能补全 `completed_at` 后的 `self`。

        Raises:
            ValueError: 当 `self.status != "done"` 且 `self.completed_at is not None` 时抛出。

        实现步骤与边界条件:
            1. 若 `self.status == "done"` 且 `self.completed_at is None`：
               自动将 `self.completed_at = datetime.now()`。
            2. 若 `self.status != "done"` 且 `self.completed_at is not None`：
               抛出 `ValueError("未完成任务不能设置 completed_at")`。
            3. 最后务必 `return self`（忘记返回 `self` 会导致模型实例化结果变成 `None`！）。
            注意：由于开启了 `validate_assignment=True`，在方法内给 `self.completed_at` 赋值时，
            只要条件分支已满足就不会无限递归；若担心递归也可使用 `object.__setattr__(self, "completed_at", ...)`。
        """
        if self.status == "done" and self.completed_at is None:
            object.__setattr__(self, "completed_at", datetime.now())
        elif self.status != "done" and self.completed_at is not None:
            raise ValueError("未完成任务不能设置 completed_at")
        return self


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
    """将 `Task` 列表包装为 `TaskStorePayload` 并序列化为带缩进的 JSON 字符串。

    Args:
        tasks (list[Task]): 待序列化的任务实体列表。

    Returns:
        str: 带 2 空格缩进的 JSON 文本（顶层包含 `"version"` 和 `"tasks"` 键）。

    实现步骤与边界条件:
        1. 构造 `payload = TaskStorePayload(tasks=tasks)`。
        2. 调用并返回 `payload.model_dump_json(indent=2)`（Pydantic v2 会自动将 `date`/`datetime` 转为 ISO 8601 字符串）。
    """
    payload = TaskStorePayload(tasks=tasks)
    return payload.model_dump_json(indent=2)


def load_tasks_json(raw_json: str) -> list[Task]:
    """从 JSON 字符串反序列化并严格校验还原出 `list[Task]`。

    Args:
        raw_json (str): 符合 `TaskStorePayload` 结构的 JSON 字符串。

    Returns:
        list[Task]: 还原并通过全部字段与跨字段校验的 `Task` 实例列表。

    Raises:
        pydantic.ValidationError: 当 JSON 语法损坏、缺少必要字段或任一任务字段不合法时自动抛出。

    实现步骤与边界条件:
        1. 调用 `payload = TaskStorePayload.model_validate_json(raw_json)`。
        2. 返回 `payload.tasks`；不要在函数内部吞掉 `ValidationError`。
    """
    payload = TaskStorePayload.model_validate_json(raw_json)
    return payload.tasks


# =============================================================================
# 自测入口：完成上面的 TODO 后运行 `python pydantic_basics_exercise.py` 验证
# =============================================================================


def _run_self_checks() -> None:
    print("开始运行 Day 16 Pydantic 基础自测...")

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

    # 6. 顺便看看自动生成的 JSON Schema（后续 LLM Function Calling / Structured Outputs 会用到！）
    schema = TaskCreate.model_json_schema()
    assert "properties" in schema and "title" in schema["properties"]
    print("[PASS] JSON Schema 导出成功，属性字段：", list(schema["properties"].keys()))
    print("\n恭喜！Day 16 Pydantic 基础全部自测项通过！")


if __name__ == "__main__":
    _run_self_checks()
