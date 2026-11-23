"""Day 8 练习：将命令行任务管理器改写为面向对象版本。

运行方式：
    python exercise.py

完成要求：
1. 补全 Task 类与 TaskManager 类中的所有 TODO。
2. 先确保底部的自测断言（run_self_tests）全部通过。
3. 再尝试取消注释 run_cli()，体验你亲手写出来的 OOP 命令行任务管理器。
"""

import json
import os


class Task:
    """表示一条具体的待办任务。"""

    def __init__(self, task_id, title, done=False, priority="medium"):
        # TODO: 初始化实例属性：
        #   - self.task_id
        #   - self.title（提示：先 .strip() 去掉首尾空白）
        #   - self.done（布尔值）
        #   - self.priority
        pass

    def mark_done(self):
        """将当前任务标记为已完成。"""
        # TODO: 把 self.done 设为 True
        pass

    def to_dict(self):
        """将 Task 对象转换为字典，便于 JSON 序列化。"""
        # TODO: 返回包含 task_id, title, done, priority 四个键的字典
        raise NotImplementedError("请实现 Task.to_dict()")

    @classmethod
    def from_dict(cls, data):
        """从字典还原一个 Task 实例。

        提示：cls 代表 Task 类本身，可直接调用 cls(...) 创建实例。
        """
        # TODO: 从 data 字典读取字段并返回一个 Task 对象
        raise NotImplementedError("请实现 Task.from_dict()")

    def summary(self):
        """返回适合展示给用户的单行文本，例如：'[ ] #1 (high) 学习 OOP' 或 '[✓] #1 (high) 学习 OOP'。"""
        # TODO: 根据 self.done 选择状态符号，返回格式化字符串
        raise NotImplementedError("请实现 Task.summary()")


class TaskManager:
    """负责管理多条 Task 以及 JSON 文件持久化。"""

    VALID_PRIORITIES = ("low", "medium", "high")

    def __init__(self, filepath="tasks_day08.json"):
        # TODO: 初始化实例属性：
        #   - self.filepath = filepath
        #   - self._tasks = []
        #   - self._next_id = 1
        #   并调用 self.load() 从文件加载已有任务
        pass

    def add_task(self, title, priority="medium"):
        """新增任务并自动保存，返回新建的 Task 对象。

        校验规则：
        - title 去除空白后不能为空，否则 raise ValueError("任务标题不能为空")
        - priority 必须在 VALID_PRIORITIES 中，否则 raise ValueError(...)
        """
        # TODO: 参数校验 -> 创建 Task -> 递增 _next_id -> 加入 _tasks -> save() -> 返回任务
        raise NotImplementedError("请实现 TaskManager.add_task()")

    def list_tasks(self, show_all=True):
        """返回任务列表。show_all=False 时仅返回未完成任务。"""
        # TODO: 返回新列表（提示：不要直接把内部列表引用暴露出去被外部随意修改）
        raise NotImplementedError("请实现 TaskManager.list_tasks()")

    def find_task(self, task_id):
        """根据 task_id 查找任务，找到返回 Task，找不到返回 None。"""
        # TODO: 遍历 self._tasks 查找匹配 task_id 的任务
        raise NotImplementedError("请实现 TaskManager.find_task()")

    def complete_task(self, task_id):
        """将指定 ID 的任务标记为已完成并保存。找到返回 True，否则返回 False。"""
        # TODO: 使用 find_task() 查找 -> mark_done() -> save()
        raise NotImplementedError("请实现 TaskManager.complete_task()")

    def delete_task(self, task_id):
        """删除指定 ID 的任务并保存。成功删除返回 True，找不到返回 False。"""
        # TODO: 找到对应任务并从 self._tasks 移除 -> save()
        raise NotImplementedError("请实现 TaskManager.delete_task()")

    def save(self):
        """将当前所有任务保存到 self.filepath（JSON 格式）。"""
        # TODO: 把 self._tasks 转成字典列表，用 json.dump(..., ensure_ascii=False, indent=2) 写入文件
        raise NotImplementedError("请实现 TaskManager.save()")

    def load(self):
        """从 self.filepath 加载任务列表，并正确更新 self._next_id。

        边界情况：
        - 如果文件不存在，保持 self._tasks 为空列表即可。
        - 如果 JSON 内容损坏或为空，打印友好提示并初始化为空列表，不要让程序崩溃。
        - 如果加载了任务，self._next_id 应设为 (最大 task_id + 1)。
        """
        # TODO: 实现文件读取、反序列化与 _next_id 计算
        pass


def run_self_tests():
    """本地自测：完成上述 TODO 后运行，检查核心功能是否符合预期。"""
    test_file = "test_tasks_day08.json"
    if os.path.exists(test_file):
        os.remove(test_file)

    try:
        manager = TaskManager(filepath=test_file)
        assert manager.list_tasks() == [], "初始列表应为空"

        t1 = manager.add_task("  学习类与对象  ", priority="high")
        t2 = manager.add_task("重构任务管理器")
        assert t1.task_id == 1 and t1.title == "学习类与对象"
        assert t2.task_id == 2 and t2.priority == "medium"
        assert len(manager.list_tasks()) == 2

        # 标记完成
        assert manager.complete_task(1) is True
        assert manager.complete_task(999) is False
        assert len(manager.list_tasks(show_all=False)) == 1
        assert "✓" in t1.summary() or "x" in t1.summary().lower()

        # 持久化重新加载测试
        reloaded = TaskManager(filepath=test_file)
        assert len(reloaded.list_tasks()) == 2, "重新加载后应保留 2 条任务"
        t3 = reloaded.add_task("验证自增 ID 不冲突")
        assert t3.task_id == 3, f"重新加载后新任务 ID 应为 3，实际为 {t3.task_id}"

        # 删除测试
        assert reloaded.delete_task(2) is True
        assert reloaded.delete_task(2) is False
        assert len(reloaded.list_tasks()) == 2

        # 异常校验测试
        try:
            reloaded.add_task("   ")
            raise AssertionError("空标题应当抛出 ValueError")
        except ValueError:
            pass

        try:
            reloaded.add_task("非法优先级测试", priority="urgent")
            raise AssertionError("非法优先级应当抛出 ValueError")
        except ValueError:
            pass

        print("全部自测通过！你的 OOP 任务管理器已经可以稳定工作。")
    finally:
        if os.path.exists(test_file):
            os.remove(test_file)


def run_cli():
    """简易命令行交互界面（自测通过后可取消 __main__ 中的注释体验）。"""
    manager = TaskManager()
    while True:
        print("\n=== OOP 任务管理器 ===")
        print("1. 新增任务  2. 查看全部  3. 仅看未完成  4. 完成任务  5. 删除任务  0. 退出")
        choice = input("请选择操作: ").strip()

        if choice == "1":
            title = input("任务标题: ")
            priority = input("优先级 (low/medium/high，回车默认 medium): ").strip() or "medium"
            try:
                task = manager.add_task(title, priority)
                print("已添加:", task.summary())
            except ValueError as e:
                print("输入有误:", e)
        elif choice == "2":
            tasks = manager.list_tasks(show_all=True)
            print("\n".join(t.summary() for t in tasks) if tasks else "暂无任务")
        elif choice == "3":
            tasks = manager.list_tasks(show_all=False)
            print("\n".join(t.summary() for t in tasks) if tasks else "没有未完成任务")
        elif choice == "4":
            raw_id = input("请输入要完成的任务 ID: ").strip()
            if raw_id.isdigit() and manager.complete_task(int(raw_id)):
                print("已标记完成！")
            else:
                print("任务不存在或 ID 无效。")
        elif choice == "5":
            raw_id = input("请输入要删除的任务 ID: ").strip()
            if raw_id.isdigit() and manager.delete_task(int(raw_id)):
                print("已删除！")
            else:
                print("任务不存在或 ID 无效。")
        elif choice == "0":
            print("再见！")
            break
        else:
            print("无效选项，请重试。")


if __name__ == "__main__":
    run_self_tests()
    # 自测通过后，取消下面这行注释来运行交互式菜单：
    # run_cli()
