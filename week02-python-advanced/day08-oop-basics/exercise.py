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
        # TODO 1: 把传入的参数保存为实例属性：
        #   - self.task_id = task_id
        #   - self.title = title.strip()   （去掉标题首尾多余空格）
        #   - self.done = bool(done)       （确保是布尔值 True / False）
        #   - self.priority = priority
        self.task_id = task_id
        self.title = title.strip()
        self.done = done
        self.priority = priority

    def mark_done(self):
        """将当前任务标记为已完成。"""
        # TODO 2: 将 self.done 设为 True
        self.done = True

    def to_dict(self):
        """将当前 Task 对象转换为字典，便于写入 JSON 文件。

        返回值示例：
            {"task_id": 1, "title": "学习 OOP", "done": False, "priority": "high"}
        """
        # TODO 3: 返回一个字典，包含以下 4 个键及对应的实例属性值（注意键名要和 from_dict 一致）：
        #   "task_id"  -> self.task_id
        #   "title"    -> self.title
        #   "done"     -> self.done
        #   "priority" -> self.priority
        t = {
            "task_id":self.task_id,
            "title":self.title,
            "done":self.done,
            "priority":self.priority
        }
        return t

    @classmethod
    def from_dict(cls, data):
        """从字典还原一个 Task 实例（与 to_dict 互为逆操作）。

        参数 data 示例：
            {"task_id": 1, "title": "学习 OOP", "done": False, "priority": "high"}
        """
        # TODO 4: 从 data 字典取出 4 个字段，调用 cls(...) 创建并返回新的 Task 对象：
        #   - task_id:  data["task_id"]
        #   - title:    data["title"]
        #   - done:     data.get("done", False)       （缺省时默认为 False）
        #   - priority: data.get("priority", "medium")（缺省时默认为 "medium"）
        #   提示：cls 代表 Task 类本身，return cls(...) 等价于 return Task(...)
        return cls(
            task_id = data["task_id"],
            title = data["title"],
            done = data["done"],
            priority = data["priority"]
        )

    def summary(self):
        """返回适合展示给用户的单行文本。

        返回值示例：
            未完成："[ ] #1 (high) 学习 OOP"
            已完成："[✓] #1 (high) 学习 OOP"
        """
        # TODO 5:
        #   第 1 步：根据 self.done 决定状态符号：已完成用 "✓"，未完成用 " "（单个空格）
        #   第 2 步：用 f-string 返回 f"[{status}] #{self.task_id} ({self.priority}) {self.title}"
        if self.done:
            return f"[✓]{self.task_id}({self.priority}){self.title}"
        else:
            return f"[ ]{self.task_id}({self.priority}){self.title}"


class TaskManager:
    """负责管理多条 Task 以及 JSON 文件持久化。"""

    VALID_PRIORITIES = ("low", "medium", "high")

    def __init__(self, filepath="tasks_day08.json"):
        # TODO 6: 初始化以下 3 个实例属性，然后加载已有数据：
        #   - self.filepath = filepath  （JSON 文件保存路径）
        #   - self._tasks = []          （存放 Task 对象的内部列表）
        #   - self._next_id = 1         （下一条新任务将分配的自增 ID）
        #   最后调用 self.load()，如果文件已存在就把历史任务读进来
        self.filepath = filepath
        self._tasks = []
        self._next_id = 1
        self.load()
        


    def add_task(self, title, priority="medium"):
        """新增任务并自动保存，返回新建的 Task 对象。

        校验规则：
        - title 去除首尾空白后不能为空，否则抛出 ValueError("任务标题不能为空")
        - priority 必须在 VALID_PRIORITIES 中，否则抛出 ValueError
        """
        # TODO 7: 按顺序完成以下步骤：
        #   第 1 步：clean_title = title.strip()；如果为空，raise ValueError("任务标题不能为空")
        #   第 2 步：如果 priority 不在 self.VALID_PRIORITIES 中，raise ValueError(f"无效优先级: {priority}")
        #   第 3 步：直接用类创建新任务：task = Task(self._next_id, clean_title, done=False, priority=priority)
        #            （注意：这里直接调 Task(...) 即可，不需要先拼字典再调 from_dict）
        #   第 4 步：self._next_id += 1（为下一次新增预留 ID）
        #   第 5 步：将 task 追加到 self._tasks（self._tasks.append(task)）
        #   第 6 步：调用 self.save() 保存到文件
        #   第 7 步：return task
        if not title.strip():
            raise ValueError
        if not priority in self.VALID_PRIORITIES:
            raise ValueError
        
        task = Task(self._next_id,title.strip(),done=False,priority=priority)
        self._next_id +=1
        self._tasks.append(task)
        self.save()
        return task

    def list_tasks(self, show_all=True):
        """返回任务列表。show_all=False 时仅返回未完成任务。"""
        # TODO 8:
        #   - 如果 show_all 为 True：返回 self._tasks 的副本，例如 return list(self._tasks)
        #     （这样外部拿到列表后就算 .append() / .clear()，也不会破坏内部的 self._tasks）
        #   - 如果 show_all 为 False：返回未完成任务组成的新列表，例如 return [t for t in self._tasks if not t.done]
        if show_all:
            return list(self._tasks)
        else:
            return [t for t in self._tasks if not t.done]

    def find_task(self, task_id):
        """根据 task_id 查找任务，找到返回对应 Task 对象，找不到返回 None。"""
        # TODO 9:
        #   - 用 for task in self._tasks: 遍历，如果 task.task_id == task_id，立刻 return task
        #   - 循环结束还没找到，return None
        for task in self._tasks:
            if task.task_id == task_id:
                return task
        return None


    def complete_task(self, task_id):
        """将指定 ID 的任务标记为已完成并保存。找到返回 True，否则返回 False。"""
        # TODO 10:
        #   第 1 步：task = self.find_task(task_id)
        #   第 2 步：如果 task is None，直接 return False
        #   第 3 步：调用 task.mark_done()，再调用 self.save()
        #   第 4 步：return True
        task = self.find_task(task_id)
        if not task:
            return False
        else:
            task.mark_done()
            self.save()
            return True
        
        
    def delete_task(self, task_id):
        """删除指定 ID 的任务并保存。成功删除返回 True，找不到返回 False。"""
        # TODO 11:
        #   第 1 步：task = self.find_task(task_id)
        #   第 2 步：如果 task is None，直接 return False
        #   第 3 步：从列表移除 self._tasks.remove(task)，再调用 self.save()
        #   第 4 步：return True
        task = self.find_task(task_id)
        if not task :
            return False
        else:
            self._tasks.remove(task)
            self.save()
            return True
        

    def save(self):
        """将当前所有任务保存到 self.filepath（JSON 格式）。"""
        # TODO 12:
        #   第 1 步：把 self._tasks 里的每个 Task 对象转成字典：
        #            data = [task.to_dict() for task in self._tasks]
        #   第 2 步：用 with open(self.filepath, "w", encoding="utf-8") as f: 打开文件
        #   第 3 步：调用 json.dump(data, f, ensure_ascii=False, indent=2) 写入文件
        task_dict =[]
        for task in self._tasks:
            task_dict.append(task.to_dict())
        with open(self.filepath,"w",encoding="utf-8") as f:
                json.dump(task_dict,f,ensure_ascii=False,indent=2)

        

    def load(self):
        """从 self.filepath 加载任务列表，并正确更新 self._next_id。

        边界情况：
        - 如果文件不存在，保持 self._tasks 为空列表即可。
        - 如果 JSON 内容损坏或为空，打印友好提示并初始化为空列表，不要让程序崩溃。
        - 如果加载了任务，self._next_id 应设为 (最大 task_id + 1)。
        """
        # TODO 13: 按顺序完成以下步骤：
        #   第 1 步：先判断文件是否存在：if not os.path.exists(self.filepath): return
        #   第 2 步：用 try ... except (json.JSONDecodeError, OSError, KeyError, TypeError): 包裹读取过程：
        #            - 用 with open(self.filepath, "r", encoding="utf-8") as f: 打开文件
        #            - raw_data = json.load(f)（得到一个字典列表）
        #            - self._tasks = [Task.from_dict(item) for item in raw_data]
        #   第 3 步：在 except 分支中打印提示，重置 self._tasks = [] 和 self._next_id = 1，然后 return
        #   第 4 步：更新自增 ID：
        #            - 如果 self._tasks 非空：self._next_id = max(t.task_id for t in self._tasks) + 1
        #            - 否则：self._next_id = 1
        
        if not os.path.exists(self.filepath):
            self._tasks = []
            return 
        try:
            with open(self.filepath,"r",encoding="utf-8") as f:
                data = json.load(f)
                self._tasks =[Task.from_dict(d) for d in data]
        except (json.JSONDecodeError, OSError, KeyError, TypeError) as e:
            print(f"出错{e}")
            self._tasks = []
            self._next_id = 1
        if not self._tasks:
            self._next_id =1
        else:
            self._next_id =max(t.task_id for t in self._tasks)+1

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
