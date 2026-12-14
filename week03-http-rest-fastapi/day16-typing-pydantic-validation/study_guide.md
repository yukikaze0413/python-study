# Day 16｜12 月 16 日：类型标注、Pydantic v2 与 FastAPI 数据验证

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 17｜12 月 9 日：类型标注与 Pydantic

## 学习目标（当天应掌握）

- 掌握 Python 类型标注（Type Hints）语法：`str`、`int`、`float`、`bool`、`list`、`dict`、`Optional`、`Union`（以及 Python 3.10+ 的 `X | Y` 联合类型写法）与 `Literal`。
- 理解**静态类型标注**与**运行时数据校验**的本质区别。
- 掌握 **Pydantic v2** 核心用法：`BaseModel`、`Field` 约束、`@field_validator` 自定义校验、嵌套模型、错误处理（`ValidationError`）与序列化/反序列化（`model_dump`、`model_dump_json`、`model_validate`）。
- 能为 Task Manager 设计一套清晰、强校验的数据模型。

---

## 今日时间表

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| 09:00–10:00 | 60 分钟 | 学习 Type Hints（基础类型、容器类型、`Optional`、`Union`、函数签名与返回值标注） |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 120 分钟 | 学习 Pydantic v2 `BaseModel`、字段验证、自定义校验器与序列化，完成 `exercise.py` |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 将数据模型接入自己的 Task Manager，测试非法输入拦截与 JSON 存取 |
| 14:45–15:15 | 30 分钟 | 总结类型标注与 Pydantic 的工程价值，写 `notes.md` 并 Commit |

---

## 核心知识精讲

### 1. Python Type Hints（类型标注）基础

Python 是动态类型语言，但当项目超过 3 个文件以后，不写类型标注就会出现“完全不知道这个函数要传什么字典、返回什么结构”的灾难。从第 3 周起，**请为你写的所有函数签名都加上类型标注**。

```python
from typing import Optional, Union

# 1. 基础类型与容器类型（Python 3.9+ 可直接用小写 list / dict）
def calc_completion_rate(completed: int, total: int) -> float:
    if total == 0:
        return 0.0
    return round(completed / total, 2)

tags: list[str] = ["backend", "urgent"]
score_map: dict[str, int] = {"alice": 95, "bob": 88}

# 2. Optional 与 Union（经典写法 vs Python 3.10+ 现代写法）
# Optional[str] 等价于 Union[str, None]，也等价于 str | None
def find_user(user_id: Union[int, str], default_name: Optional[str] = None) -> str | None:
    if str(user_id) == "1":
        return "Alice"
    return default_name
```

> **极其重要的认知**：Python 解释器在**运行时不会强制检查** Type Hints！
> 如果你写了 `def add(a: int, b: int) -> int:`，运行时传 `add("1", "2")` 并不会报错，而是返回 `"12"`。
> Type Hints 的作用是：给 IDE 自动补全、给同事当活文档、给静态检查工具（如 `mypy`/`pyright`）扫描，以及**作为 Pydantic / FastAPI 运行时校验的元信息来源**。

### 2. 为什么 AI Agent 和后端开发离不开 Pydantic？

在真实项目中，外部输入（用户的 CLI/HTTP 请求、JSON 文件、甚至 LLM 返回的 JSON 字符串）都是**不可信的**：
- 字段可能缺失、类型可能是 `"3"` 而不是 `3`、优先级可能是 `"super-duper-high"` 而不是枚举值、标题可能是纯空格 `"   "`。

**Pydantic** 读取你的 Type Hints，在**对象创建的那一刻（运行时）**自动完成两件事：
1. **类型解析与强制转换（Coercion）**：比如把 `"42"` 转成 `int(42)`，把 ISO 时间字符串转成 `datetime` 对象。
2. **严格数据校验（Validation）**：如果不合法，立刻抛出结构化的 `ValidationError`，清晰告诉你哪个字段错、为什么错。

> **提前剧透**：下周学 FastAPI 时，接口请求体就是 Pydantic Model；第 6–7 周学 LLM Function Calling 和 Structured Outputs 时，工具参数 Schema 和模型结构化输出同样是用 Pydantic Model 定义的！

### 3. Pydantic v2 核心语法速览

先确认你安装的是 Pydantic v2（`pip install pydantic`，版本 `2.x`）：

```python
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, ValidationError, field_validator


class NoteItem(BaseModel):
    # Field 用来声明默认值、长度/数值范围约束和字段说明（description 会直接用于 API/LLM 文档！）
    title: str = Field(..., min_length=1, max_length=80, description="笔记标题")
    category: Literal["study", "work", "life"] = Field(default="study", description="分类")
    importance: int = Field(default=3, ge=1, le=5, description="重要程度 1~5")
    tags: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    note: str | None = None

    # 自定义字段校验器（Pydantic v2 使用 @field_validator + @classmethod）
    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("title 不能为空白字符")
        return cleaned


# 1) 正常创建（注意：importance 传入字符串 "4" 会被自动转为 int 4）
item = NoteItem(title="  学习 Pydantic  ", importance="4")
print(item.title)       # "学习 Pydantic"（已被 validator 清洗！）
print(item.importance)  # 4 (int)

# 2) 非法输入会抛出 ValidationError
try:
    NoteItem(title="   ", importance=99)
except ValidationError as exc:
    print("校验失败：", exc.errors())
```

> **注意可默认容器的坑**：在 Pydantic 模型中，给 `list` / `dict` 设置默认值时，请写 `Field(default_factory=list)`，养成与 Python `dataclass` 一致的好习惯，避免可变默认对象被共享或误用。

### 4. 数据序列化与反序列化（Pydantic v2 API）

Pydantic v2 提供了一组非常统一的导出与导入方法，在做 JSON 持久化、HTTP 响应、日志打印时天天用到：

```python
# 对象 -> Python 字典
data_dict: dict = item.model_dump()
data_dict_json_mode: dict = item.model_dump(mode="json")  # datetime 会自动转成 ISO 字符串

# 对象 -> JSON 字符串（可直接写入文件）
json_str: str = item.model_dump_json(indent=2)

# Python 字典 -> Pydantic 对象（会触发完整校验！）
item_from_dict = NoteItem.model_validate(data_dict)

# JSON 字符串 -> Pydantic 对象（从文件读取后一步还原并校验！）
item_from_json = NoteItem.model_validate_json(json_str)

# 导出 JSON Schema（FastAPI OpenAPI 文档和 LLM Function Calling 工具描述的底层原理！）
schema = NoteItem.model_json_schema()
```

### 5. 不可变更新与嵌套模型

Pydantic 模型支持嵌套（例如一个 `TaskBoard` 包含 `tasks: list[Task]`），也支持使用 `model_copy(update={...})` 安全地创建修改后的副本（注意：默认 `model_copy` 不重跑校验，如需更新字段时依然校验，可以在模型里配置 `model_config = ConfigDict(validate_assignment=True)`）。

---

## 动手练习说明

请打开同目录下的 [exercise.py](./exercise.py)，按文件中的 `# TODO` 完成以下练习：

1. **Part 1：补全纯 Python 函数的类型标注**（包含 `list`、`dict`、`Optional` / `Union` / `|`）。
2. **Part 2：使用 Pydantic v2 设计 Task Manager 数据模型**：
   - `TaskCreate`：用于接收创建任务时的外部输入（`title`、`description`、`priority`、`tags`、`due_date`），包含 `Field` 约束和 `@field_validator`（标题去空白且非空、标签自动去重和转小写）。
   - `Task`：完整的任务实体模型（包含 `id`、`status`、`created_at`、`completed_at` 等字段），以及跨字段业务规则校验（如使用 `@model_validator` 确保 `status == "done"` 时自动或必须具备 `completed_at`）。
   - `TaskListPayload`：嵌套容器模型，用于整体序列化/反序列化任务列表 JSON 文件。
3. **Part 3：实现序列化与安全解析辅助函数**：
   - `serialize_tasks_to_json(tasks)` 与 `load_tasks_from_json(raw_json)`，并优雅捕获 `ValidationError`。
4. 运行 `python exercise.py`，验证 `if __name__ == "__main__":` 中的所有自测用例全部通过！

---

## 常见坑与排错指南

1. **坑 1：照抄网上的旧教程，把 Pydantic v1 API 写进 v2 环境**
   - **现象**：报 `AttributeError` 或大量 `PydanticDeprecatedSince20` 警告。
   - **对照修正**：
     - `.dict()` → `.model_dump()`
     - `.json()` → `.model_dump_json()`
     - `.parse_obj()` → `.model_validate()`
     - `.parse_raw()` → `.model_validate_json()`
     - `@validator` → `@field_validator`（必须配 `@classmethod`）
     - `class Config:` → `model_config = ConfigDict(...)`
2. **坑 2：修改已创建对象的属性时没有触发校验**
   - **现象**：`task = Task(title="ok")`，随后 `task.title = ""` 竟然没报错！
   - **原因**：Pydantic 默认只在初始化时校验，赋值时为了性能不校验。
   - **解决**：在模型类中加上 `model_config = ConfigDict(validate_assignment=True)`。
3. **坑 3：用标准库 `json.dumps(task.model_dump())` 时报错 `TypeError: Object of type datetime is not JSON serializable`**
   - **解决**：直接使用 `task.model_dump_json()`，或者使用 `task.model_dump(mode="json")` 再传给 `json.dumps()`。
4. **坑 4：`@field_validator` 忘了加 `@classmethod` 装饰器**
   - **原因**：Pydantic v2 规定校验器方法第一个参数是 `cls`，必须加上 `@classmethod`，且 `@field_validator(...)` 放在 `@classmethod` 的**上面**。

---

## 自测问答（不看资料能讲出来才算过）

1. Python 的 Type Hints 会在代码运行时阻止错误类型传入吗？它和 Pydantic 各自解决什么问题？
2. `Optional[int]` 和 `Union[int, str]` 分别代表什么？在 Python 3.10+ 中如何用更简洁的 `|` 语法表示？
3. Pydantic v2 中，`model_dump()`、`model_dump(mode="json")` 和 `model_dump_json()` 三者返回结果有何不同？
4. `@field_validator` 和 `@model_validator` 分别适合做什么校验？请各举一个 Task Manager 中的例子。
5. `model_json_schema()` 生成的结果有什么用？（提示：想想后面的 FastAPI 和 LLM 工具调用）

---

## 延伸阅读

- Pydantic v2 官方文档（Models）：https://docs.pydantic.dev/latest/concepts/models/
- Pydantic v2 Validators 指南：https://docs.pydantic.dev/latest/concepts/validators/
- Pydantic v2 Serialization 指南：https://docs.pydantic.dev/latest/concepts/serialization/
- Python `typing` 模块官方文档：https://docs.python.org/3/library/typing.html

---

## 模块 2：Day 25｜12 月 17 日：Pydantic 与数据验证

## 当天应掌握

- 能使用 **Pydantic v2** 设计职责分离的 **Request Model**（如 `TaskCreate`、`TaskUpdate`）与 **Response Model**（如 `TaskResponse`、`TaskListResponse`）。
- 熟练使用字段类型标注、`Field(...)` 约束（长度、范围、正则、默认值与 `default_factory`）、`Literal` / `Enum` 以及嵌套模型。
- 能编写 `@field_validator` 和 `@model_validator` 实现跨字段或复杂业务规则校验。
- 理解 FastAPI 在校验失败时自动生成的 `422 Unprocessable Entity` 错误结构，以及 `response_model` 对敏感字段的自动过滤作用。

---

## 今日时间表（约 4 小时 15 分钟）

| 时间 | 时长 | 学习任务 |
|---|---:|---|
| 09:00–10:00 | 60 分钟 | 学习 Pydantic v2 的 Request Model、Response Model、字段类型、默认值与 `Field` 约束 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 120 分钟 | 掌握嵌套模型、`@field_validator`、错误响应结构，完成 `schemas.py` 与 `app.py` 的数据验证升级 |
| 14:00–14:45 | 45 分钟 | 启动服务并用 Swagger UI / Python 故意构造各种错误输入（空标题、超长文本、非法枚举、错误类型、非法截止时间）验证拦截效果 |
| 14:45–15:15 | 30 分钟 | 整理 Pydantic v2 常用写法，填写 `notes.md`，完成 Git Commit |

---

## 核心知识精讲

### 1. 为什么 Request Model 和 Response Model 要分开设计？

昨天的 `app.py` 里我们用 `dict[str, Any]` 写了一堆手动 `if` 判断，既冗长又无法在 Swagger UI 中生成清晰的字段文档。使用 Pydantic 后，一个核心设计原则是**按用途拆分模型**：

| 模型类别 | 职责 | 包含哪些字段 |
|---|---|---|
| **Base 模型** | 放通用共享字段 | 如 `title`、`description` |
| **Create 请求模型** | 校验客户端新建提交的数据 | 只包含客户端能决定的字段（**不含** `id`、`created_at`） |
| **Update 请求模型** | 校验部分更新（PATCH）提交的数据 | 所有字段设为可选 `T \| None = None`，配合 `model_dump(exclude_unset=True)` |
| **Response 响应模型** | 定义返回给客户端的契约 & **过滤内部/敏感字段** | 包含 `id`、`created_at` 等，但自动剔除 `password_hash`、`internal_secret` 等敏感字段 |

> **AI Agent 实战预告**：第 6–8 周写 LLM Function Calling 和 Structured Output 时，你传入 OpenAI / Claude / LangGraph 的参数 Schema 本质上就是这里的 Pydantic `BaseModel`！

### 2. Pydantic v2 核心语法速览（概念示例）

下面以"课程（Course）与讲师（Instructor）"为例演示 Pydantic v2 常用特性（注意我们使用 Pydantic **v2** API，避免过时的 v1 写法如 `class Config`、`.dict()`、`@validator`）：

```python
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field, field_validator


class Difficulty(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class Instructor(BaseModel):
    """嵌套子模型：讲师信息。"""
    name: str = Field(..., min_length=1, max_length=50)
    email: str = Field(..., pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class CourseCreate(BaseModel):
    """请求模型：禁止客户端传未声明的多余字段（extra='forbid'）。"""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(..., min_length=2, max_length=100, description="课程名称")
    difficulty: Difficulty = Difficulty.BEGINNER
    # 重要：可变默认值（list/dict）必须用 default_factory，绝不能写 tags: list[str] = []！
    tags: list[str] = Field(default_factory=list, max_length=5)
    instructor: Instructor  # 嵌套模型会自动递归校验！

    @field_validator("tags")
    @classmethod
    def normalize_tags(cls, value: list[str]) -> list[str]:
        cleaned = [t.strip().lower() for t in value if t.strip()]
        # 去重同时保序
        return list(dict.fromkeys(cleaned))


class CourseResponse(BaseModel):
    """响应模型：即使服务端对象多了 internal_note，FastAPI 也会自动过滤掉。"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    difficulty: Difficulty
    tags: list[str]
    instructor: Instructor
    created_at: datetime
```

### 3. `model_dump(exclude_unset=True)`：优雅实现 PATCH 部分更新

假设客户端发送 `PATCH /api/v1/tasks/1`，Body 为 `{"status": "done"}`：
- 如果直接 `payload.model_dump()`，没有传的字段（如 `title=None`、`priority=None`）也会出现在字典里，容易把原数据误覆盖成 `None`！
- 使用 `payload.model_dump(exclude_unset=True)`，字典里**只包含客户端真正在 JSON 里传了的键**（即 `{"status": "done"}`），完美区分"客户端没传这个字段"和"客户端显式传了 `null`"。

### 4. FastAPI 如何返回 422 校验错误响应？

当客户端发送不符合 Pydantic 规则的 JSON 时，你的路由函数甚至**不会被执行**，FastAPI 会自动返回 `422 Unprocessable Entity` 和结构化错误数组：

```json
{
  "detail": [
    {
      "type": "string_too_short",
      "loc": ["body", "title"],
      "msg": "String should have at least 1 character",
      "input": ""
    }
  ]
}
```

- `loc` 精确指明了出错位置（如 `["body", "subtasks", 0, "title"]` 表示嵌套数组第 0 个子任务的标题错了）；
- `msg` 给出了可读的错误原因。

### 5. `Query()` 与 `Path()` 参数校验

除了 Request Body，FastAPI 也支持直接给路径参数和查询参数加约束：

```python
from typing import Annotated
from fastapi import Path, Query

@app.get("/items/{item_id}")
def read_item(
    item_id: Annotated[int, Path(ge=1, description="资源 ID，必须为正整数")],
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    ...
```

---

## 动手练习说明

今天的练习包含两个协作文件：[schemas.py](./schemas.py)（专注数据模型设计）和 [app.py](./app.py)（将模型集成到 FastAPI 接口中）。

### 第 1 步：完善 `schemas.py`
1. 定义枚举 `TaskStatus`（`todo`、`in_progress`、`done`）与 `TaskPriority`（`low`、`medium`、`high`）。
2. 定义嵌套子模型 `SubTask`（字段：`title: str` 长度 1–100、`done: bool = False`）。
3. 定义 `TaskCreate`：
   - 配置 `model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")`；
   - `title`: 必填，`1 <= len <= 100`；
   - `description`: 可选字符串，默认 `""`，最长 `1000`；
   - `status`: `TaskStatus = TaskStatus.TODO`；
   - `priority`: `TaskPriority = TaskPriority.MEDIUM`；
   - `tags`: `list[str]`（默认空列表，最多 10 个标签）；使用 `@field_validator("tags")` 自动去首尾空格、转小写、过滤空标签并去重；
   - `subtasks`: `list[SubTask]`（嵌套模型列表，默认空列表，最多 20 个）；
   - `due_date`: `datetime | None = None`；编写 `@field_validator("due_date")` 校验如果传入了 `due_date`，其不能早于当前时间（注意处理带时区 vs 不带时区的 `datetime` 对比问题！）。
4. 定义 `TaskUpdate`（用于 `PATCH` 部分更新）：所有可更新字段均为可选且默认 `None`，保持与 `TaskCreate` 一致的长度/枚举/标签校验规则。
5. 定义 `TaskResponse`（包含 `id`、`created_at`、`updated_at` 及任务字段，**不包含**内部字段如 `internal_secret`）与 `TaskListResponse`（包含 `items: list[TaskResponse]`、`total`、`limit`、`offset`）。

### 第 2 步：完善 `app.py`
1. 将路由的请求体参数声明为 `TaskCreate` / `TaskUpdate`，并为每个路由配置 `response_model=TaskResponse` 或 `response_model=TaskListResponse`。
2. 在内部存储字典中故意额外写入一个内部字段（例如 `"internal_audit_note": "secret-for-server-only"`），观察 `response_model` 是否自动将其从 HTTP 响应中过滤掉！
3. 使用 `Query(ge=1, le=100)`、`Path(ge=1)` 约束查询与路径参数。
4. 在 `PATCH /api/v1/tasks/{task_id}` 中使用 `payload.model_dump(exclude_unset=True)` 精确更新传入字段。
5. 启动服务并在 `/docs` 中测试**至少 6 种错误输入**：
   - `title` 为纯空格 `"   "`；
   - `priority` 传入 `"urgent"`（不在枚举中）；
   - 请求体携带未知字段 `"is_admin": true`（触发 `extra="forbid"`）；
   - 嵌套 `subtasks` 里某一项缺少 `title`；
   - `due_date` 设为过去时间（例如 `2020-01-01T00:00:00Z`）；
   - 查询参数 `limit=500` 或路径参数 `task_id=0`。

---

## 常见坑与排错指南

1. **混用 Pydantic v1 与 v2 API**
   - **常见报错**：`PydanticDeprecatedSince20` 警告，或 `.dict()` / `@validator` 行为不符合预期。
   - **正确做法**：全程使用 v2 语法：`model_dump()`（替代 `.dict()`）、`model_validate()`（替代 `.parse_obj()`）、`model_config = ConfigDict(...)`（替代 `class Config`）、`@field_validator`（替代 `@validator`）。
2. **`datetime` 时区对比报错：`TypeError: can't compare offset-naive and offset-aware datetimes`**
   - **原因**：前端常传带 `Z` 或 `+08:00` 的 aware datetime，而 `datetime.now()` 默认返回无时区的 naive datetime。
   - **解决**：统一转为 UTC aware datetime：若 `value.tzinfo is None`，先用 `value.replace(tzinfo=timezone.utc)`，再与 `datetime.now(timezone.utc)` 比较。
3. **在 `TaskUpdate` 中直接用 `payload.model_dump(exclude_none=True)` 而不是 `exclude_unset=True`**
   - **区别**：如果用户故意传 `{"due_date": null}` 想**清空**截止日期，`exclude_none=True` 会把 `due_date` 忽略掉导致清不掉；而 `exclude_unset=True` 能保留用户显式传入的 `None`！
4. **验证 `tags: list[str] = []` 踩可变默认参数坑**
   - **建议**：在 Pydantic 中统一养成写 `Field(default_factory=list)` 的好习惯，避免任何共享引用隐患。

---

## 自测问答（不看资料能讲出来才算过）

1. 为什么不能只定义一个 `Task` 模型同时用于创建请求、更新请求和响应输出？
2. `ConfigDict(extra="forbid")` 和默认设置（`extra="ignore"`）在处理未知 JSON 字段时有什么区别？
3. 在实现 `PATCH` 接口时，`model_dump(exclude_unset=True)` 和 `model_dump(exclude_none=True)` 的本质区别是什么？
4. 当你在路由函数里返回了一个包含 `password_hash` 字段的字典，但路由声明了 `response_model=UserPublicResponse`，客户端最终能看到 `password_hash` 吗？为什么？
5. 在 Pydantic v2 中，如何对嵌套列表字段（例如 `subtasks: list[SubTask]`）自动完成每条子项的字段校验？

---

## 延伸阅读

- FastAPI Request Body：https://fastapi.tiangolo.com/tutorial/body/
- FastAPI Response Model：https://fastapi.tiangolo.com/tutorial/response-model/
- Pydantic v2 Validators 官方文档：https://docs.pydantic.dev/latest/concepts/validators/
- Pydantic v2 Fields 官方文档：https://docs.pydantic.dev/latest/concepts/fields/
