# Day 8 学习笔记｜11 月 30 日：面向对象编程基础

## 1. 今日学会的核心知识点

- **类与对象的区别**：类（`class`）相当于“设计图纸/模具”，定义了某类事物有哪些属性和方法（如 `Task`、`TaskManager`）；对象/实例是按图纸造出来的具体个体（如 `t1`、`t2`），彼此数据独立互不干扰。
- **`__init__` 与 `self` 的作用**：`__init__` 在创建对象时自动执行，用于初始化实例属性；`self` 代表“当前正在调用方法的那个实例对象本身”，通过 `self.xxx` 可以准确读写属于该对象的数据。
- **类属性 vs 实例属性**：类属性直接写在类体中、所有实例共享（如 `TaskManager.VALID_PRIORITIES`）；实例属性写在 `__init__` 里绑定到 `self` 上、每个实例各自独立。可变对象（如 `self._tasks = []`）绝不能写成类属性。
- **封装的意义**：把相关数据（如任务列表、自增 ID）和操作数据的方法（增删改查、存取文件）打包在一起；用单下划线 `_tasks`、`_next_id` 约定为内部状态，对外只暴露 `add_task()`、`complete_task()`、`list_tasks()` 等受控入口，并在方法里做参数校验和返回列表副本，防止内部数据被乱改。
- **`@classmethod`、`cls` 与 `to_dict` / `from_dict`**：`json` 模块不能直接序列化自定义对象，因此存盘前用实例方法 `to_dict(self)` 把 `Task` 转成字典；读盘后还没有 `Task` 实例（没有 `self`），需要用类方法 `@classmethod` 修饰的 `from_dict(cls, data)`，通过 `cls(...)`（等价于 `Task(...)`）把字典还原成 `Task` 对象。

## 2. 仍然模糊 / 卡壳的地方

- 刚开始对 `@classmethod`、`cls` 以及 `from_dict` 的用途不太理解，容易在 `add_task()` 里也绕路去拼字典再调 `from_dict`；理清后记住：**平时新建对象直接 `Task(...)`，只有从 JSON 字典还原对象时才用 `Task.from_dict(data)`**。
- 写代码时偶发变量名/函数名拼写错误（如 `_task` vs `_tasks`、`json.laod`、`uf-8`），写完需要养成跑测试 + 仔细看报错行的习惯。

## 3. 报错与解决记录表

| 报错信息 | 出现场景 | 根因分析 | 解决方法 |
|---|---|---|---|
| `KeyError: 'task_id'` | `to_dict()` / `from_dict()` 配合读写 JSON 时 | `to_dict()` 返回的键名写成了 `"id"`，但 `from_dict()` 按 `"task_id"` 读取，两边键名不一致 | 统一 `to_dict()` 和 `from_dict()` 的字典键名为 `"task_id"` |
| `LookupError: unknown encoding: uf-8` | `TaskManager.load()` 打开 JSON 文件时 | `encoding="uf-8"` 漏拼了字母 `t` | 改为 `encoding="utf-8"` |
| `AttributeError: module 'json' has no attribute 'laod'` | `TaskManager.load()` 解析 JSON 时 | `json.laod(f)` 方法名拼写错误 | 改为 `json.load(f)` |
| 异常处理后 `_tasks` 未被正确清空 | `TaskManager.load()` 的 `except` 分支 | 写成了 `self._task = []`（少了个 `s`），新建了无关属性而非重置 `self._tasks` | 改为 `self._tasks = []`，并在 `except` 末尾 `return` |

## 4. Git Commit 记录

- Commit Hash / Message：待提交（参考：`feat(day08): 完成 OOP 任务管理器练习与学习笔记`）

## 5. 明日待办（Day 9：继承、组合与特殊方法）

- [ ] 复习今天写的 `Task` 和 `TaskManager` 类
- [ ] 思考：如果任务管理器要支持多个用户（`User`），应该用继承还是组合？
