"""Day 16（第 3 周）动手练习：FastAPI 配套的 Pydantic v2 请求/响应数据模型（Schemas）。

学习目标 / 业务背景：
    真实 Web API 通常把“请求输入模型（Create / Update）”与“响应输出模型（Response / ListResponse）”严格分离：
    - `TaskCreate`：拦截非法枚举、超长标题、非法多余字段（`extra="forbid"`）、过去截止时间与脏标签；
    - `TaskUpdate`：全部字段可选，配合 `model_dump(exclude_unset=True)` 支撑优雅的 PATCH 部分更新；
    - `TaskResponse`：配合 FastAPI 的 `response_model` 自动过滤掉服务端内部审计/敏感字段，防止数据泄露；
    - `SubTask`：演示嵌套子模型的组合建模与自动 OpenAPI Schema 生成。

前置依赖与运行方式（Windows PowerShell，在 day16-typing-pydantic-validation 目录执行）：
    1. 安装依赖：
       pip install "pydantic>=2.0"
    2. 独立运行本文件快速自测 Pydantic 模型与 4 组非法输入拦截：
       python schemas.py
    3. 完成本文件与 `app.py` 后，启动 FastAPI 服务：
       uvicorn app:app --reload --host 127.0.0.1 --port 8000

任务清单：
    1. 为 `SubTask.title` 补充 `Field(..., min_length=1, max_length=100)` 长度约束。
    2. 为 `TaskCreate` 补充全部 `Field(...)` 约束（含字符串长度、列表最大长度 `max_length=10`/`20`），
       并实现 `validate_tags` 与 `validate_due_date` 两个 `@field_validator`。
    3. 为 `TaskUpdate` 补充全部可选字段的 `Field(...)` 约束以及 `tags` / `due_date` 校验器（传入 `None` 时直接放行）。

核心工具与函数参数速查（API Reference）：
    1. class MyEnum(str, Enum)（字符串枚举混入）
       - 优势：同时继承 `str` 与 `Enum`，使枚举值可直接作为字符串比较和 JSON 序列化，且 FastAPI `/docs` 会自动生成下拉选项。
       - 常用属性：`TaskStatus.TODO.value == "todo"`。

    2. pydantic.ConfigDict(str_strip_whitespace=True, extra="forbid", from_attributes=True)
       - `str_strip_whitespace=True`：在校验 `min_length` / `max_length` 之前先自动去除所有 `str` 字段首尾空格，
         因此 `{"title": "   "}` 会先被清洗为 `""`，再被 `min_length=1` 自动拦截！
       - `extra="forbid"`：禁止客户端提交模型中未声明的多余字段（防脏参数与 Mass Assignment 漏洞）。
       - `from_attributes=True`：允许 `TaskResponse.model_validate(orm_obj)` 从普通对象属性（如未来 SQLAlchemy ORM 模型）读取字段。

    3. pydantic.Field(default=..., *, default_factory=..., min_length=None, max_length=None, description=None)
       - 对 `str` 字段：`min_length=1, max_length=100` 校验字符长度。
       - 对 `list[T]` 字段：在 Pydantic v2 中，`max_length=10` 同样适用于容器元素个数上限（取代了旧版 `max_items`！）。
       - 对可选字段（`TaskUpdate`）：写作 `Field(default=None, min_length=1, max_length=100)`，
         当客户端不传或传 `None` 时跳过长度检查，传入字符串时才执行 `1..100` 检查。

    4. @pydantic.field_validator(*fields, mode="after") + @classmethod
       - 签名：`def validate_tags(cls, value: list[str]) -> list[str]:`（`TaskUpdate` 中参数与返回类型为 `list[str] | None`）。
       - 规则：校验失败 `raise ValueError("中文提示")`；通过则 `return cleaned_value`。

    5. dict.fromkeys(iterable) -> dict
       - 用法：`list(dict.fromkeys(cleaned_tags))` 利用 Python 3.7+ 字典保序特性实现 O(n) 保序去重。

    6. 时区安全的 datetime 比较（避开 TypeError！）
       - `datetime.now(timezone.utc)`：带 UTC 时区的 aware datetime。
       - 坑点：客户端可能传无时区字符串 `"2030-01-01T12:00:00"`（naive datetime，`value.tzinfo is None`），
         直接与 aware datetime 比较会触发 `TypeError: can't compare offset-naive and offset-aware datetimes`！
       - 标准写法：
         - `value.tzinfo is None` 时：`value.replace(tzinfo=timezone.utc)`（视作 UTC）；
         - 已有时区时：`value.astimezone(timezone.utc)`（统一换算到 UTC）。

    7. pydantic.ValidationError
       - `exc.error_count() -> int`：返回本次校验总共捕获的错误个数。
       - `exc.errors() -> list[dict]`：返回结构化错误明细列表，每项含 `loc`（出错字段路径）、`msg`、`type`。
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

    字段约束要求：
        - `model_config` 已配置 `str_strip_whitespace=True, extra="forbid"`。
        - `title` (`str`): 必填，去除首尾空白后长度 1~100（请用 `Field(..., min_length=1, max_length=100)` 约束）。
        - `done` (`bool`): 可选，默认 `False`。
    """

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(..., min_length=1, max_length=100, description="子任务标题")
    done: bool = Field(default=False, description="子任务是否完成")


class TaskCreate(BaseModel):
    """创建任务请求模型（Request Model）。

    字段与校验要求：
        1. `model_config` 启用 `str_strip_whitespace=True` 与 `extra="forbid"`。
        2. `title`: 必填，长度 1~100（`Field(..., min_length=1, max_length=100)`）。
        3. `description`: 默认 `""`，最大长度 1000（`Field(default="", max_length=1000)`）。
        4. `status`: `TaskStatus`，默认 `TaskStatus.TODO`。
        5. `priority`: `TaskPriority`，默认 `TaskPriority.MEDIUM`。
        6. `tags`: `list[str]`，`default_factory=list`，最多 10 个标签（`max_length=10`）。
        7. `subtasks`: `list[SubTask]`，`default_factory=list`，最多 20 个子任务（`max_length=20`）。
        8. `due_date`: `datetime | None = None`。
        9. `validate_tags`：清洗标签（去空白、小写、过滤空串、保序去重），且单标签长度 <= 30。
        10. `validate_due_date`：不为 `None` 时，统一转换到 UTC 后校验必须晚于当前 UTC 时间。
    """

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(..., min_length=1, max_length=100, description="任务标题")
    description: str = Field(default="", max_length=1000, description="任务详细描述")
    status: TaskStatus = Field(default=TaskStatus.TODO, description="任务状态")
    priority: TaskPriority = Field(default=TaskPriority.MEDIUM, description="任务优先级")
    tags: list[str] = Field(default_factory=list, max_length=10, description="任务标签列表")
    subtasks: list[SubTask] = Field(default_factory=list, max_length=20, description="嵌套子任务列表")
    due_date: datetime | None = Field(default=None, description="任务截止时间（ISO 8601）")

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str]) -> list[str]:
        """清洗并校验任务标签列表。

        Args:
            value (list[str]): 外部传入的原始标签列表，例如 `[" FastAPI ", "pydantic", "FASTAPI", "  "]`。

        Returns:
            list[str]: 清洗去重且保持原顺序的标签列表，例如 `["fastapi", "pydantic"]`。

        Raises:
            ValueError: 当任一非空标签清洗后长度超过 30 字符时抛出。

        实现步骤与边界条件:
            1. 遍历 `value`，对每个元素执行 `tag = item.strip().lower()`。
            2. 若 `not tag`（空字符串）则跳过；若 `len(tag) > 30` 则抛出 `ValueError("单个标签长度不能超过 30 个字符")`。
            3. 使用 `list(dict.fromkeys(cleaned))` 去重并保持首次出现顺序后返回。
        """
        cleaned: list[str] = []
        for item in value:
            tag = item.strip().lower()
            if not tag:
                continue
            if len(tag) > 30:
                raise ValueError("单个标签长度不能超过 30 个字符")
            cleaned.append(tag)
        return list(dict.fromkeys(cleaned))

    @field_validator("due_date")
    @classmethod
    def validate_due_date(cls, value: datetime | None) -> datetime | None:
        """校验任务截止时间必须晚于当前 UTC 时间。

        Args:
            value (datetime | None): Pydantic 自动从 ISO 8601 字符串解析得到的 `datetime` 对象或 `None`。

        Returns:
            datetime | None: 校验通过时返回 `None` 或规范化后的 UTC `datetime`。

        Raises:
            ValueError: 当 `value` 早于或等于当前 UTC 时间 `datetime.now(timezone.utc)` 时抛出。

        实现步骤与边界条件:
            1. 若 `value is None`，直接返回 `None`。
            2. 统一时区以避免 naive/aware 比较报错：
               `normalized = value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)`。
            3. 若 `normalized <= datetime.now(timezone.utc)`，抛出 `ValueError("due_date 必须晚于当前时间")`。
            4. 返回 `normalized`（或原 `value`）。
        """
        if value is None:
            return None
        normalized = (
            value.replace(tzinfo=timezone.utc)
            if value.tzinfo is None
            else value.astimezone(timezone.utc)
        )
        if normalized <= datetime.now(timezone.utc):
            raise ValueError("due_date 必须晚于当前时间")
        return normalized


class TaskUpdate(BaseModel):
    """部分更新任务请求模型（PATCH Request Model）。

    字段与校验要求：
        - 所有字段均可选且默认 `None`，确保客户端只需传要修改的字段（如 `{"status": "done"}`）。
        - 启用 `str_strip_whitespace=True` 与 `extra="forbid"`。
        - 字段约束与 `TaskCreate` 保持一致：`title` 1~100、`description` <=1000、`tags` <=10、`subtasks` <=20。
        - 编写 `@field_validator("tags")` 与 `@field_validator("due_date")`：
          当字段值为 `None` 时直接返回 `None`，否则执行与 `TaskCreate` 相同的清洗与未来时间校验
          （可直接调用辅助函数或复用 `TaskCreate.validate_tags` / `TaskCreate.validate_due_date`）。
    """

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=100, description="任务标题")
    description: str | None = Field(default=None, max_length=1000, description="任务详细描述")
    status: TaskStatus | None = Field(default=None, description="任务状态")
    priority: TaskPriority | None = Field(default=None, description="任务优先级")
    tags: list[str] | None = Field(default=None, max_length=10, description="任务标签列表")
    subtasks: list[SubTask] | None = Field(default=None, max_length=20, description="嵌套子任务列表")
    due_date: datetime | None = Field(default=None, description="任务截止时间（ISO 8601）")

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return TaskCreate.validate_tags(value)

    @field_validator("due_date")
    @classmethod
    def validate_due_date(cls, value: datetime | None) -> datetime | None:
        return TaskCreate.validate_due_date(value)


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
