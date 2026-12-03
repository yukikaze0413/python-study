"""
Day 7 第一周验收项目：命令行任务管理器（CLI Task Manager）

验收目标（请尽量不看前几天教程独立完成！）：
1. 代码结构清晰，总规模约 120~180 行，拆分为存储层、业务层、交互层。
2. 支持功能：添加任务、查看任务（全部/待办/已完成）、关键词搜索、标记完成/取消、删除任务、统计概览。
3. 使用 JSON 文件持久化保存任务，正确处理文件不存在、JSON 格式损坏、非法输入等异常。
4. 运行 run_acceptance_tests() 断言测试全部通过，并在终端完成全流程手工测试。

运行方式：
    python exercise.py
"""

from datetime import datetime
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "tasks.json"
VALID_PRIORITIES = ("low", "medium", "high")


# ============================================================
# 1. 存储层：JSON 加载与保存
# ============================================================

def load_tasks(file_path):
    """从 JSON 文件加载任务列表；文件缺失、损坏或非列表时返回 []。"""
    # TODO: 实现带异常处理的 JSON 读取
    # 提示：捕获 FileNotFoundError、json.JSONDecodeError、OSError，并检查 isinstance(data, list)
    try:
        with open(file_path,"r",encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data,list):
                return data
            else:
                return []
    except (FileNotFoundError,json.JSONDecodeError,OSError) as e:
        print(f"读取失败{e}")
        return []


def save_tasks(file_path, tasks):
    """将任务列表保存到 JSON 文件（UTF-8，中文不转义，缩进 2 空格）。"""
    # TODO: 实现带异常处理的 JSON 写入，成功返回 True，失败返回 False
    try :
        with open(file_path,"w",encoding="utf-8") as f:
            json.dump(tasks,f,ensure_ascii=False,indent=2)
            return True
    except (FileNotFoundError,json.JSONDecodeError,OSError) as e :
        print(f"写入任务列表失败{e}")
        return False


# ============================================================
# 2. 业务层：纯数据操作（不直接调用 input）
# ============================================================

def generate_next_id(tasks):
    """生成下一个不重复的自增整数 ID（空列表返回 1，否则返回最大 id + 1）。"""
    # TODO: 不要用 len(tasks) + 1！
    if not tasks:
        return 1
    else:
        return max(t["id"] for t in tasks)+1



def find_task_by_id(tasks, task_id):
    """按整数 task_id 查找任务字典，找到返回字典，未找到返回 None。"""
    # TODO: 实现查找
    for t in tasks:
        if task_id == t["id"]:
            return t
    return None


def add_task(tasks, title, priority="medium"):
    """创建并添加一条新任务。

    参数:
        tasks (list): 当前任务列表
        title (str): 任务标题（strip 后不能为空）
        priority (str): "low" / "medium" / "high"，默认 "medium"

    返回:
        (bool, dict 或 str):
            - 成功返回 (True, 新任务字典)
            - 失败返回 (False, 错误提示字符串)
    """
    # TODO:
    # 1. 清洗 title（strip），为空则返回 (False, "任务标题不能为空")
    # 2. 清洗 priority（strip + lower），不在 VALID_PRIORITIES 则返回 (False, 提示)
    # 3. 构造任务字典：
    #    {
    #        "id": generate_next_id(tasks),
    #        "title": clean_title,
    #        "priority": clean_priority,
    #        "done": False,
    #        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    #    }
    # 4. append 到 tasks 并返回 (True, new_task)
    clean_title = title.strip()
    clean_priority = priority.strip().lower()
    if not clean_title:
        return (False,"任务标题不能为空")
    if not clean_priority in VALID_PRIORITIES:  
        return (False,"请输入合法优先级")
    t = {
        "id": generate_next_id(tasks),
        "title": clean_title,
        "priority": clean_priority,
        "done": False,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    tasks.append(t)
    return (True,t)


def filter_tasks(tasks, status="all"):
    """按完成状态筛选任务。

    参数:
        status (str): "all"（全部） / "todo"（未完成） / "done"（已完成）

    返回:
        list: 筛选后的任务列表
    """
    # TODO: 根据 status 返回对应任务列表
    if status == "all":
        return list(tasks)
    elif status == "todo":
        return [t for t in tasks if not t["done"]]
    elif status == "done":
        return [t for t in tasks if t["done"]]
    return []


def search_tasks(tasks, keyword):
    """按标题模糊搜索任务（不区分大小写），返回匹配的任务列表。"""
    # TODO: keyword 清洗后为空返回 []，否则返回标题包含 keyword 的任务列表
    clean_kw = keyword.strip().lower()
    kw_list = []
    if not clean_kw:
        return []
    for t in tasks :
        if clean_kw in t["title"].lower():
            kw_list.append(t)
    return kw_list



def toggle_task_done(tasks, task_id):
    """切换指定任务的完成状态（False <-> True）。

    返回:
        dict 或 None: 找到并更新后返回该任务字典；未找到返回 None
    """
    # TODO: 调用 find_task_by_id，存在则翻转 task["done"] = not task["done"]
    for t in tasks:
        if t["id"] == task_id:
            t["done"] = not t["done"]
            return t
    return None


def delete_task(tasks, task_id):
    """按整数 task_id 删除任务。成功返回被删除的任务字典，未找到返回 None。"""
    # TODO: 遍历查找索引并 pop 删除
    for i,t in enumerate(tasks):
        if t["id"] == task_id:
            return tasks.pop(i)
    return None


def get_task_summary(tasks):
    """统计任务概览信息，返回字典。

    返回字典示例:
        {
            "total": 总数,
            "done": 已完成数,
            "todo": 待办数,
            "completion_rate": 完成率（0.0 ~ 100.0 的浮点数）,
            "high_priority_todo": 高优先级待办数,
        }
    """
    # TODO: 计算以上 5 项统计指标（注意 total == 0 时 completion_rate 为 0.0）
    total = len(tasks)
    done = 0
    todo = 0
    high_todo = 0
    for t in tasks:
        if t["done"] == True:
            done+=1
        elif t["priority"] == "low" or t["priority"] == "medium":
            todo +=1
        else:
            todo+=1
            high_todo+=1
    if total == 0:
        cr = 0.0
    else:
        cr = (done/total)*100
    return {
        "total":total,
        "done": done,
        "todo": todo,
        "completion_rate": cr,
        "high_priority_todo": high_todo,
    }



# ============================================================
# 3. 交互层：命令行展示与输入处理
# ============================================================

def print_tasks(tasks):
    """以清晰美观的格式打印任务列表。"""
    if not tasks:
        print("（当前没有符合条件的任务）")
        return

    # TODO:
    # 打印类似：
    # ID  状态  优先级   创建时间           标题
    # --------------------------------------------------
    # 1   [ ]   high    2026-11-29 10:30   完成第 1 周验收项目
    print(f"ID    状态    优先级    创建时间    标题")
    print("-"*40)
    for t in tasks:
        print(f"{t["id"]}    {t["done"]}    {t["priority"]}    {t["created_at"]}    {t["title"]}")
    return []


def read_task_id(prompt="请输入任务 ID："):
    """读取并解析一个正整数任务 ID；输入不合法时提示并返回 None。"""
    # TODO: 读取 input(prompt)，尝试 int() 转换，捕获 ValueError
    try:
        task_id = int(input(prompt))
        return task_id
    except ValueError:
        print("ID不合法")
        return None 



def handle_add(tasks):
    """交互式添加任务并自动保存。"""
    # TODO: 读取标题和优先级（回车默认 medium），调用 add_task，成功则 save_tasks
    title = input("请输入标题").strip()
    priority = input("请输入优先级").strip() or "medium"
    flag,inf_str = add_task(tasks,title,priority)
    if flag :
        save_tasks(DATA_FILE,tasks)
    else:
        print(f"{inf_str}")


def handle_list(tasks):
    """交互式按状态查看任务（all / todo / done）。"""
    # TODO: 让用户选择 1.全部 2.待办 3.已完成，调用 filter_tasks + print_tasks
    num = input("请输入数字选择 1.全部 2.待办 3.已完成")
    match num:
        case "1":
            show_task = filter_tasks(tasks,"all")
            print_tasks(show_task)
        case "2":
            show_task = filter_tasks(tasks,"todo")
            print_tasks(show_task)
        case "3":
            show_task = filter_tasks(tasks,"done")
            print_tasks(show_task)
        case _ :
            print("无效输入")


def handle_search(tasks):
    """交互式搜索任务。"""
    # TODO: 读取关键词，调用 search_tasks + print_tasks
    kw = input("请输入关键词")
    target_tasks = search_tasks(tasks,kw)
    print_tasks(target_tasks)


def handle_toggle(tasks):
    """交互式切换任务完成状态并自动保存。"""
    # TODO: 读取 task_id，调用 toggle_task_done，成功则 save_tasks 并打印最新状态
    task_id = read_task_id()
    t = toggle_task_done(tasks,task_id)
    if t :
        save_tasks(DATA_FILE,tasks)
        print(t) 



def handle_delete(tasks):
    """交互式删除任务并自动保存。"""
    # TODO: 读取 task_id，调用 delete_task，成功则 save_tasks 并打印被删任务标题
    task_id = read_task_id()
    d = delete_task(tasks,task_id)
    if d :
        save_tasks(DATA_FILE,tasks)
        print(d["title"])  


def handle_summary(tasks):
    """展示任务统计概览。"""
    # TODO: 调用 get_task_summary(tasks) 并使用 f-string 美观输出
    summary = get_task_summary(tasks)
    print(f"{summary["total"]}    {summary["done"]}    {summary["todo"]}    {summary["completion_rate"]}    {summary["high_priority_todo"]}")


# ============================================================
# 4. 验收自动化测试与主入口
# ============================================================

def run_acceptance_tests():
    """核心业务逻辑验收测试（完成业务层后取消 main 中注释即可运行）。"""
    demo_tasks = []

    ok1, t1 = add_task(demo_tasks, "复习 Python 变量与循环", "high")
    ok2, t2 = add_task(demo_tasks, "整理第 1 周笔记", "medium")
    ok3, t3 = add_task(demo_tasks, "准备第 2 周环境", "low")
    assert ok1 and ok2 and ok3
    assert [t1["id"], t2["id"], t3["id"]] == [1, 2, 3]

    # 空标题与非法优先级应拒绝
    ok_empty, _ = add_task(demo_tasks, "   ", "high")
    ok_prio, _ = add_task(demo_tasks, "测试任务", "urgent")
    assert ok_empty is False and ok_prio is False

    # 删除中间任务后，新任务 ID 必须自增为 4，不能与 3 冲突
    removed = delete_task(demo_tasks, 2)
    assert removed is not None and removed["id"] == 2
    ok4, t4 = add_task(demo_tasks, "提交本周代码到 GitHub", "high")
    assert ok4 and t4["id"] == 4

    # 切换完成状态与筛选
    toggled = toggle_task_done(demo_tasks, 1)
    assert toggled is not None and toggled["done"] is True
    assert len(filter_tasks(demo_tasks, "done")) == 1
    assert len(filter_tasks(demo_tasks, "todo")) == 2

    # 搜索（不区分大小写）
    found = search_tasks(demo_tasks, "python")
    assert len(found) == 1 and found[0]["id"] == 1

    # 统计汇总
    summary = get_task_summary(demo_tasks)
    assert summary["total"] == 3
    assert summary["done"] == 1
    assert summary["todo"] == 2
    assert summary["high_priority_todo"] == 1

    print("恭喜！命令行任务管理器核心逻辑验收测试全部通过！")


def main():
    # TODO: 完成业务层后，先取消下一行注释跑通自动化验收测试！
    run_acceptance_tests()

    tasks = load_tasks(DATA_FILE)
    print(f"欢迎使用命令行任务管理器（数据文件：{DATA_FILE.name}，当前共 {len(tasks)} 条任务）")

    while True:
        print("\n=== 命令行任务管理器（第 1 周验收项目）===")
        print("1. 添加任务")
        print("2. 查看任务（全部 / 待办 / 已完成）")
        print("3. 搜索任务")
        print("4. 标记完成 / 取消完成")
        print("5. 删除任务")
        print("6. 任务统计概览")
        print("0. 保存并退出")

        choice = input("请选择操作 (0-6)：").strip()

        if choice == "0":
            save_tasks(DATA_FILE, tasks)
            print("所有任务已保存，第 1 周圆满收官！")
            break
        elif choice == "1":
            handle_add(tasks)
        elif choice == "2":
            handle_list(tasks)
        elif choice == "3":
            handle_search(tasks)
        elif choice == "4":
            handle_toggle(tasks)
        elif choice == "5":
            handle_delete(tasks)
        elif choice == "6":
            handle_summary(tasks)
        else:
            print("无效选项，请输入 0 到 6。")


if __name__ == "__main__":
    main()
