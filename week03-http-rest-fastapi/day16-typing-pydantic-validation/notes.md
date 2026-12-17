# Day 16 学习笔记｜12 月 16 日：类型标注、Pydantic v2 与 FastAPI 数据验证

**日期**：2026 年 12 月 17 日

---

## 1. 今日学会的核心知识点

- **Python Type Hints 与运行时数据校验的区别**：
  - Python 解释器在**运行时不会强制检查**类型标注（`str`、`int`、`list[T]`、`dict[K, V]`、`Optional[T]`、`Union[A, B]` / `A | B`、`Literal[...]`）；类型标注主要用于 IDE 补全、静态分析与契约文档。
  - **Pydantic v2** 在对象初始化/反序列化（运行时）读取类型标注，自动完成**类型转换（Coercion）**（如 `"2026-12-13"` → `date`、ISO 8601 字符串 → `datetime`）与**严格数据校验（Validation）**，不合法时抛出结构化的 `ValidationError`。
  - 边界陷阱：Python 中 `bool` 是 `int` 的子类（`isinstance(True, int) == True`），手写 `parse_task_id` 校验正整数 ID 时必须**优先排除 `isinstance(raw_id, bool)`**。
- **Pydantic v2 核心建模与校验机制（`pydantic_basics_exercise.py`）**：
  - **严格使用 v2 API**：`model_dump()`、`model_dump(mode="json")`、`model_dump_json(indent=2)`、`model_validate()`、`model_validate_json()`、`model_json_schema()`、`model_config = ConfigDict(...)`、`@field_validator`、`@model_validator`，避免混用已废弃的 v1 语法（`.dict()`、`.json()`、`.parse_raw()`、`@validator`、`class Config`）。
  - **可变默认值必须使用 `default_factory`**：列表与当前时间分别写成 `Field(default_factory=list)` 与 `Field(default_factory=datetime.now)`，避免实例间共享同一可变对象或时间戳固定为模块导入时刻。
  - **单字段校验 vs 跨字段校验**：
    - `@field_validator("title")` / `@field_validator("tags")`（搭配 `@classmethod`）适合做单字段清洗与规则校验（如标题去空白、标签去空白转小写并用 `list(dict.fromkeys(...))` 保序去重）。
    - `@model_validator(mode="after")`（普通实例方法，最后必须 `return self`）适合跨字段业务一致性校验（如 `Task.sync_completed_at` 确保 `status == "done"` 自动补全 `completed_at`，而未完成任务禁止携带 `completed_at`）。
  - **赋值时重跑校验**：默认仅在初始化时校验，配置 `model_config = ConfigDict(validate_assignment=True)` 后，修改已创建实例的属性（如 `task.status = "done"` 或 `task.title = "   "`）也会重新触发字段与模型校验。
  - **JSON Schema 导出**：`Model.model_json_schema()` 自动导出标准 JSON Schema，是 FastAPI OpenAPI 文档与后续 LLM Function Calling / Structured Outputs 的底层基石。
- **职责分离的 FastAPI Schemas 设计（`schemas.py`）**：
  - **字符串枚举混入**：`class TaskStatus(str, Enum)` 与 `class TaskPriority(str, Enum)` 同时具备枚举校验、直接字符串比较、JSON 序列化及 Swagger UI 下拉选项生成能力。
  - **嵌套子模型与严格配置**：`SubTask` 嵌套到 `TaskCreate.subtasks: list[SubTask] = Field(default_factory=list, max_length=20)` 中会自动递归校验；配置 `ConfigDict(str_strip_whitespace=True, extra="forbid")` 可在长度校验前自动去除首尾空白并禁止客户端注入未声明字段（防范 Mass Assignment）。
  - **时区安全的 `datetime` 比较**：在 `validate_due_date` 中统一将无时区 naive `datetime`（`value.tzinfo is None`）用 `.replace(tzinfo=timezone.utc)` 视作 UTC、带时区 aware `datetime` 用 `.astimezone(timezone.utc)` 换算到 UTC，再与 `datetime.now(timezone.utc)` 比较，彻底避免 `TypeError`。
  - **Create / Update / Response 模型拆分**：`TaskCreate` 只收客户端可定字段；`TaskUpdate` 全部字段设为 `T | None = None` 并复用标签与截止时间校验；`TaskResponse`（配置 `from_attributes=True` 为后续 ORM 铺路）与 `TaskListResponse` 定义对外响应契约。
- **FastAPI 声明式校验与响应过滤（`app.py`）**：
  - **参数元数据校验**：使用 `Annotated[TaskStatus | None, Query(alias="status")]` 解决函数参数与 `fastapi.status` 的命名冲突（对外仍接收 `?status=todo`）；使用 `Query(ge=1, le=100)`、`Query(min_length=1, max_length=50)` 与 `Path(ge=1)` 自动将越界请求拦截为 `422 Unprocessable Entity`。
  - **`response_model` 自动字段裁剪**：服务端在 `TASKS_DB` 记录中故意写入 `"internal_audit_note": "only-for-backend-debug"`，配置 `response_model=TaskResponse` / `TaskListResponse` 后，FastAPI 在序列化阶段会自动剔除模型未声明的内部字段，防止敏感数据泄露。
  - **PATCH 部分更新与设计选择**：
    - 使用 `payload.model_dump(exclude_unset=True)` 仅提取客户端本次显式传入的字段，与 `exclude_none=True` 区分开来——这样客户端传 `{"due_date": null}` 可以真正清空截止日期，而未传字段不会被误覆盖为 `None`。
    - **空更新 `{}` 策略**：当 `update_data` 为空时返回 `400 Bad Request`（`"At least one field must be provided for update"`），明确提示调用方至少提交一个待修改字段，避免无意义刷新 `updated_at`。
    - **非空字段显式传 `null` 保护**：因为 `TaskUpdate` 允许各字段默认 `None`，若客户端显式传 `{"title": null}`，仅靠 `exclude_unset=True` 会把 `None` 写进 `TASKS_DB` 并导致 `TaskResponse` 触发 `500`；在 `patch_task` 中显式校验非空字段集合（`title`、`description`、`status`、`priority`、`tags`、`subtasks`），拦截并返回 `400`，同时放行 `{"due_date": null}`。

---

## 2. 仍然模糊 / 卡壳的地方

- **`str_strip_whitespace=True` 与手动 `@field_validator` 的执行顺序**：
  - `ConfigDict(str_strip_whitespace=True)` 会在内建 `min_length`/`max_length` 约束之前剥离首尾空白，因此 `schemas.py` 里 `{"title": "   "}` 会先变成 `""` 再被 `min_length=1` 直接拦截；而在 `pydantic_basics_exercise.py` 中 `str_strip_whitespace=False`，`{"title": "   "}` 会绕过 `min_length=1` 进入 `@field_validator("title")` 才被拦截。需要清晰区分“字段内建约束”与“前后置校验器（`mode="before"` / `mode="after"`）”的执行时机。
- **开启 `validate_assignment=True` 时在 `@model_validator` 内修改字段**：
  - 在 `Task.sync_completed_at` 中如果直接 `self.completed_at = datetime.now()` 会再次触发赋值校验（虽然满足退出条件不会死循环），使用 `object.__setattr__(self, "completed_at", datetime.now())` 可避免二次触发校验，但需注意它不会自动把字段名加入 `model_fields_set`。
- **`PATCH` 中“未传字段”与“显式传 `null`”的双重语义**：
  - 在 `TaskUpdate` 中所有字段都标注为 `T | None = None`，这让 Pydantic 同时放行了“省略字段”和“显式传 `null`”；对可空字段（`due_date`）这是预期行为，但对不可空字段（如 `title`）必须在业务层或自定义校验器里额外防呆。

---

## 3. 报错与解决记录表

| 报错信息 | 出现场景 | 根因分析 | 解决方法 |
|---|---|---|---|
| `TypeError: can't compare offset-naive and offset-aware datetimes`（重点规避） | 在 `validate_due_date` 中直接拿无时区字符串（如 `"2099-06-01T12:00:00"`）解析出的 naive `datetime` 与 `datetime.now(timezone.utc)` 比较 | naive `datetime`（`tzinfo is None`）无法直接与带时区的 aware `datetime` 做大小比较 | 统一转为 UTC aware `datetime`：`value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)` 后再比较 |
| `ResponseValidationError` / `500 Internal Server Error`（PATCH 边界防呆） | 若客户端向 `PATCH /api/v1/tasks/{id}` 传入 `{"title": null}`，直接执行 `task.update(payload.model_dump(exclude_unset=True))` | `TaskUpdate.title` 为 `str \| None = None`，通过入参校验后 `title=None` 会覆盖内存记录，导致 `TaskResponse`（要求 `title: str`）序列化失败 | 在 `patch_task` 中对不可空字段集合检查 `value is None`，提前返回 `400 Bad Request` 而不污染 `TASKS_DB`，同时保留 `{"due_date": null}` 清空能力 |
| `isinstance(True, int)` 返回 `True`（潜在边界） | `parse_task_id(True)` 若先判断 `isinstance(raw_id, int)` 会把布尔值 `True` 误解析为任务 ID `1` | Python 中 `bool` 继承自 `int`（`True == 1`、`False == 0`） | 在 `parse_task_id` 第一行优先判断 `if isinstance(raw_id, bool): return None` |
| `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated` | 使用 `fastapi.testclient.TestClient` 跑端到端接口验证脚本时出现警告（不影响功能，所有断言通过） | 当前环境中的新版 Starlette/FastAPI 提示 `TestClient` 未来迁移到 `httpx2` | 了解版本演进提示，功能测试全部通过；后续在 Day 18 `pytest` 接口测试时关注测试客户端依赖版本 |

---

## 4. Git Commit 记录

- Commit Hash / Message：待提交（参考：`feat(day16): 完成类型标注、Pydantic v2 与 FastAPI 数据验证练习与笔记`）
- 本日完成的文件：
  - `week03-http-rest-fastapi/day16-typing-pydantic-validation/pydantic_basics_exercise.py`
  - `week03-http-rest-fastapi/day16-typing-pydantic-validation/schemas.py`
  - `week03-http-rest-fastapi/day16-typing-pydantic-validation/app.py`
  - `week03-http-rest-fastapi/day16-typing-pydantic-validation/notes.md`

---

## 5. 明日待办（Day 17：FastAPI 依赖注入与异步接口）

- [ ] 启动 Day 16 服务（`uvicorn app:app --reload --host 127.0.0.1 --port 8000`），在 Swagger UI (`/docs`) 直观对比引入 Pydantic v2 后自动生成的嵌套 Schema、下拉枚举与 `422` 响应结构
- [ ] 阅读 `week03-http-rest-fastapi/day17-fastapi-di-async/study_guide.md`，学习 `Depends` 依赖注入、分层解耦（Repository / Service）以及 `async def` 异步接口
- [ ] 完成 Day 17 `app.py` 的依赖注入与异步接口实战练习，并记录 `notes.md`
