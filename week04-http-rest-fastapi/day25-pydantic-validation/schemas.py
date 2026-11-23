"""Day 25 动手练习：Pydantic v2 数据模型与校验规则。

可以独立运行本文件来快速自测你的 Pydantic 模型：
    python schemas.py
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


class TaskStatus(str, Enum):
    """任务状态枚举。"""

    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"


class TaskPriority(str, Enum):
    """任务优先级枚举。"""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class SubTask(BaseModel):
    """嵌套子任务模型。

    TODO 要求：
    - model_config 配置 str_strip_whitespace=True, extra="forbid"
    - title: str，长度 1~100
    - done: bool，默认 False
    """

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    # TODO: 使用 Field(...) 为 title 添加 min_length=1, max_length=100 约束
    title: str
    done: bool = False


class TaskCreate(BaseModel):
    """创建任务请求模型（Request Model）。

    TODO 要求：
    1. model_config 启用 str_strip_whitespace=True 与 extra="forbid"。
    2. title: 必填，长度 1~100。
    3. description: 默认 ""，最大长度 1000。
    4. status: TaskStatus，默认 TaskStatus.TODO。
    5. priority: TaskPriority，默认 TaskPriority.MEDIUM。
    6. tags: list[str]，使用 default_factory=list，最多 10 个标签。
    7. subtasks: list[SubTask]，使用 default_factory=list，最多 20 个子任务。
    8. due_date: datetime | None = None。
    9. 编写 @field_validator("tags")：清洗每个标签（去空格、转小写、过滤空串、去重保序），
       且单个标签长度不能超过 30 字符（否则 raise ValueError）。
    10. 编写 @field_validator("due_date")：如果不为 None，校验其必须晚于当前 UTC 时间
        （注意处理 naive datetime 与 aware datetime 的时区统一问题）。
    """

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    # TODO: 补充完整的 Field(...) 约束
    title: str = Field(..., description="任务标题")
    description: str = Field(default="", description="任务详细描述")
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    tags: list[str] = Field(default_factory=list, description="任务标签列表")
    subtasks: list[SubTask] = Field(default_factory=list, description="嵌套子任务列表")
    due_date: datetime | None = Field(default=None, description="任务截止时间（ISO 8601）")

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str]) -> list[str]:
        """TODO: 清洗并校验标签列表。"""
        # 提示：
        # 1. 遍历 value，对每个元素 strip().lower()
        # 2. 跳过空字符串；若长度 > 30 抛出 ValueError
        # 3. 使用 dict.fromkeys(...) 去重并保持顺序
        return value

    @field_validator("due_date")
    @classmethod
    def validate_due_date(cls, value: datetime | None) -> datetime | None:
        """TODO: 校验截止时间不能早于当前时间。"""
        # 提示：
        # if value is None: return None
        # normalized = value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
        # 若 normalized <= datetime.now(timezone.utc): raise ValueError("due_date 必须晚于当前时间")
        return value


class TaskUpdate(BaseModel):
    """部分更新任务请求模型（PATCH Request Model）。

    TODO 要求：
    - 所有字段均可选且默认 None。
    - 启用 str_strip_whitespace=True 与 extra="forbid"。
    - 字段约束与 TaskCreate 保持一致（title 1~100、description <=1000、tags <=10、subtasks <=20）。
    - 当传入 tags 或 due_date 时，同样执行清洗/时间合法性校验。
    """

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    # TODO: 为各可选字段补全 Field(...) 约束和 validator
    title: str | None = None
    description: str | None = None
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    tags: list[str] | None = None
    subtasks: list[SubTask] | None = None
    due_date: datetime | None = None


class TaskResponse(BaseModel):
    """单条任务响应模型（Response Model）。

    说明：
    只暴露给客户端的公开字段，用于配合 FastAPI 的 response_model
    自动过滤掉服务端内部敏感/审计字段。
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    status: TaskStatus
    priority: TaskPriority
    tags: list[str]
    subtasks: list[SubTask]
    due_date: datetime | None
    created_at: datetime
    updated_at: datetime


class TaskListResponse(BaseModel):
    """分页任务列表响应模型。"""

    items: list[TaskResponse]
    total: int
    limit: int
    offset: int


if __name__ == "__main__":
    print("=== 自测 1：合法 TaskCreate 输入 ===")
    valid_task = TaskCreate(
        title="  完成 Pydantic 数据验证练习  ",
        priority=TaskPriority.HIGH,
        tags=[" FastAPI ", "pydantic", "FASTAPI", "  "],
        subtasks=[SubTask(title="定义 Request/Response 模型")],
    )
    print("清洗后的结果:", valid_task.model_dump())

    print("\n=== 自测 2：尝试传入非法字段（观察 ValidationError） ===")
    bad_payloads = [
        {"title": "   "},  # 应触发 min_length=1 校验失败
        {"title": "合法标题", "priority": "super_high"},  # 非法枚举
        {"title": "合法标题", "unknown_field": 123},  # extra="forbid"
        {"title": "合法标题", "due_date": "2020-01-01T00:00:00Z"},  # 过去时间
    ]
    for idx, bad in enumerate(bad_payloads, start=1):
        try:
            TaskCreate.model_validate(bad)
            print(f"用例 {idx} 未拦截（请检查 TODO 校验逻辑是否已补全）: {bad}")
        except ValidationError as exc:
            print(f"用例 {idx} 成功拦截 ({exc.error_count()} 个错误): {exc.errors()[0]['msg']}")
