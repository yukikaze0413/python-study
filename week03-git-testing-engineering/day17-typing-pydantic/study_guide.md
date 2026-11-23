# Day 17｜12 月 9 日：类型标注与 Pydantic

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
