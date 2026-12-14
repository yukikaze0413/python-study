r"""Day 44（第 9 周）动手练习（上）：Agent Memory 基础（短期记忆、长期记忆与 Token 预算裁剪）。

================================================================================
一、学习目标与业务背景
================================================================================
生产级 AI Agent 往往要支持多轮深度调研与跨会话个性化服务，直接把所有历史消息一股脑塞进 LLM
很快会触发三大事故：
  1. 上下文窗口溢出 & Token 费用爆炸；
  2. 机械按条数截断把 `assistant(tool_calls)` 和紧随其后的 `tool` 响应拆散，导致 OpenAI 协议直接报 400 错误；
  3. 会话重开后 Agent 彻底“失忆”，忘记用户的研究主题与输出偏好。

本练习纯用 Python 标准库从零打造一套工程级记忆子系统：
  - 中英文混合 Token 启发式估算；
  - 保护 `tool_calls <-> tool` 配对不被拆散的**原子消息分组裁剪** + **滚动摘要归档**；
  - 支持 JSON 持久化与重启恢复的 `ShortTermMemory`；
  - 按 `user_id` 隔离、支持 Upsert 更新与关键词召回的 `LongTermMemory`；
  - 统一组装最终 `messages` 列表的 `AgentMemoryFacade`。

================================================================================
二、前置依赖与运行方式
================================================================================
1. 依赖要求：仅需 Python 3.10+ 标准库（零第三方必装依赖；若本地安装了 `tiktoken` 可选增强）。

2. 终端运行（Windows PowerShell）：
   cd "d:\python study\week09-agent-memory-mcp\day44-memory-and-checkpoints"
   python memory_manager.py

3. 预期现象：
   完成所有 `# TODO:` 后运行自检脚本，将依次验证 Token 估算、会话持久化重启加载、原子工具消息组保护、
   滚动摘要、长期记忆 Upsert/检索与统一门面组装，最终打印“Day 44 所有自检全部通过！”。

================================================================================
三、任务清单
================================================================================
- [ ] 任务 1：实现 `estimate_text_tokens(text)` 与 `estimate_message_tokens(message)`。
- [ ] 任务 2：实现 `group_atomic_messages(messages)` —— 保护 `assistant(tool_calls) + tool...` 原子组。
- [ ] 任务 3：实现 `ShortTermMemory` 的 `add_message`、`save`、`load`、`get_trimmed_messages`、`trim_and_summarize`。
- [ ] 任务 4：实现 `LongTermMemory` 的 `remember`、`recall`、`search`、`save`、`load`。
- [ ] 任务 5：实现 `AgentMemoryFacade.build_prompt_messages` —— 融合长期记忆、滚动摘要与裁剪后的短期历史。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. ord（Python 内置函数）与向上取整
   - `ord(c: str) -> int`：返回单个 Unicode 字符的码点；`ord(ch) < 128` 即可高效区分 ASCII（英文/数字/符号）
     与非 ASCII 字符（中文等）。
   - 向上取整：可导入 `math.ceil(x: float) -> int`，或用整数公式 `(ascii_count + 3) // 4`。

2. json.dumps & json.loads
   - `json.dumps(obj: Any, *, ensure_ascii: bool = True, indent: int | None = None) -> str`：
     * **Windows 中文持久化务必传 `ensure_ascii=False`**，否则中文会被转义为 `\uXXXX` 难以肉眼排查；
     * `indent=2` 用于落盘美化；估算 `tool_calls` Token 时可省略 `indent` 避免引入多余缩进空格。
   - `json.loads(s: str) -> Any`：反序列化 JSON 字符串；内容损坏时抛出 `json.JSONDecodeError`。

3. pathlib.Path（文件读写与目录创建）
   - `Path.mkdir(parents: bool = False, exist_ok: bool = False) -> None`：递归创建存储目录。
   - `Path.exists() -> bool`：判断持久化文件是否已存在。
   - `Path.write_text(data: str, encoding: str | None = None) -> int`：
     * **Windows 平台必须显式指定 `encoding="utf-8"`**，避免默认 GBK 导致生僻字或 emoji 报 `UnicodeEncodeError`！
   - `Path.read_text(encoding: str | None = None) -> str`：同样必须指定 `encoding="utf-8"`。

4. dataclasses（`MemoryItem` 序列化）
   - `@dataclass` + `field(default_factory=...)`：避免可变默认值（如 `list`）在实例间共享。
   - `asdict(obj) -> dict[str, Any]`：将 `MemoryItem` 递归转换为纯字典，直接交给 `json.dumps()` 持久化；
     反序列化时用 `MemoryItem(**item_dict)` 还原对象。

5. datetime.now(timezone.utc).isoformat()
   - `datetime.now(tz=timezone.utc).isoformat() -> str`：生成带时区的标准 ISO-8601 UTC 时间戳
     （如 `"2026-01-01T08:00:00+00:00"`），避免跨机器/时区排序错乱。

6. typing.Callable（摘要回调协议）
   - `SummarizerFn = Callable[[str, list[MessageDict]], str]`：
     接收 `(old_summary, dropped_messages)` 并返回合并后的 `new_summary`；通过依赖注入解耦摘要策略
     （本地测试注入 `simple_rule_summarizer`，线上可无缝换为真实 LLM 摘要函数）。
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


MessageDict = dict[str, Any]
SummarizerFn = Callable[[str, list[MessageDict]], str]


def estimate_text_tokens(text: str) -> int:
    """估算一段纯文本的 Token 数量（中英文混合启发式）。

    Args:
        text (str): 待估算的纯文本字符串（支持空串、纯英文、纯中文及中英文混排）。

    Returns:
        int: 估算的 Token 数量。空字符串返回 ``0``；任意非空字符串保证返回值 ``>= 1``。

    Raises:
        无主动业务异常。

    实现步骤与边界条件:
        1. 空串快速返回：若 ``not text``，直接返回 ``0``。
        2. 统计字符构成：遍历 ``text``，统计 ``ord(ch) < 128`` 的 ``ascii_count`` 与其余 ``non_ascii_count``。
        3. 启发式换算（向上取整）：ASCII 按约 4 字符 ≈ 1 token，非 ASCII（如中文）按约 1 字符 ≈ 1.5 token，
           即 ``int(math.ceil(ascii_count / 4 + non_ascii_count * 1.5))``（或等价纯整数向上取整公式）。
        4. 返回 ``max(1, estimated)`` 确保短非空文本（如 ``"a"``）至少计为 1 token。
        5. 可选增强：若尝试使用 ``tiktoken``，务必包在 ``try...except ImportError`` 中，确保无该依赖时正常运行。
    """
    # TODO: 实现中英文混合 Token 估算逻辑
    raise NotImplementedError("TODO: 实现 estimate_text_tokens")


def estimate_message_tokens(message: MessageDict) -> int:
    """估算单条消息（含固定协议头开销、``content`` 及可选 ``tool_calls``）的 Token 占用。

    Args:
        message (MessageDict): 单条消息字典，典型结构::

            {
                "role": "assistant",
                "content": "",
                "tool_calls": [{"id": "call_1", "name": "search_papers", "arguments": '{"q": "EEG"}'}],
                "name": "search_papers",  # 可选
            }

    Returns:
        int: 该条消息的总估算 Token 数（至少为固定格式开销 4）。

    Raises:
        无；字段缺失或 ``content`` 为 ``None`` 时应平稳按 0 处理。

    实现步骤与边界条件:
        1. 初始化基础协议开销 ``tokens = 4``（模拟 role、消息边界特殊 token）。
        2. 读取 ``content = message.get("content")``：若为 ``str``，累加 ``estimate_text_tokens(content)``；
           若为其他非空结构（如 list/dict），可 ``json.dumps(..., ensure_ascii=False)`` 后估算。
        3. 若 ``message.get("tool_calls")`` 非空，调用 ``json.dumps(message["tool_calls"], ensure_ascii=False)``
           序列化后累加 ``estimate_text_tokens(...)``。
        4. 可选：若包含 ``name`` 字段且为字符串，亦可计入 ``estimate_text_tokens(message["name"])``。
    """
    # TODO: 计算单条消息的总 Token 估算值
    raise NotImplementedError("TODO: 实现 estimate_message_tokens")


def group_atomic_messages(messages: list[MessageDict]) -> list[list[MessageDict]]:
    """将消息列表拆分为不可分割的原子消息组，保护 ``tool_calls`` 与 ``tool`` 响应配对不被裁剪拆散。

    Args:
        messages (list[MessageDict]): 按时间顺序（从旧到新）排列的原始消息列表。

    Returns:
        list[list[MessageDict]]: 原子消息组列表，保持原始相对顺序，展平后与 ``messages`` 完全一致。
        示例：``[user, assistant(tool_calls), tool_1, tool_2, assistant]`` 将被分组为::

            [
                [user],
                [assistant(tool_calls), tool_1, tool_2],
                [assistant],
            ]

    Raises:
        无；输入空列表 ``[]`` 时返回 ``[]``。

    实现步骤与边界条件:
        1. 使用索引游标 ``i = 0`` 顺序扫描 ``messages``。
        2. 若 ``messages[i].get("role") == "assistant"`` 且 ``bool(messages[i].get("tool_calls"))`` 为真：
           - 新建组 ``group = [messages[i]]``，推进 ``i += 1``；
           - 使用 ``while i < len(messages) and messages[i].get("role") == "tool":`` 将紧随其后的
             所有连续 ``tool`` 消息全部并入同一 ``group`` 并推进 ``i``。
        3. 否则将该条消息单独成组 ``[messages[i]]``，推进 ``i += 1``。
        4. 返回所有分组构成的二维列表。
    """
    # TODO: 实现原子消息分组逻辑
    raise NotImplementedError("TODO: 实现 group_atomic_messages")


@dataclass
class MemoryItem:
    """单条长期记忆记录。"""

    key: str
    content: str
    tags: list[str] = field(default_factory=list)
    updated_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class ShortTermMemory:
    """单会话短期记忆管理器：负责历史保存、持久化加载、Token 预算裁剪与滚动摘要。"""

    def __init__(
        self,
        session_id: str,
        storage_dir: Path,
        system_prompt: str = "你是一个严谨的科研调研助手。",
    ) -> None:
        self.session_id = session_id
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.file_path = self.storage_dir / f"session_{session_id}.json"

        self.system_prompt = system_prompt
        self.running_summary: str = ""
        self.messages: list[MessageDict] = []

    def add_message(
        self,
        role: str,
        content: str,
        *,
        tool_calls: list[dict[str, Any]] | None = None,
        tool_call_id: str | None = None,
        name: str | None = None,
    ) -> MessageDict:
        """向当前会话追加一条消息，并返回构建好的消息字典。

        Args:
            role (str): 消息角色，常见值为 ``"user"``、``"assistant"``、``"tool"``。
            content (str): 消息正文（当 ``assistant`` 仅发起工具调用时可为空字符串 ``""``）。
            tool_calls (list[dict[str, Any]] | None, optional): 工具调用列表，仅在非 ``None`` 时写入。
            tool_call_id (str | None, optional): ``tool`` 消息对应的调用 ID，仅在非 ``None`` 时写入。
            name (str | None, optional): 工具名称，仅在非 ``None`` 时写入。

        Returns:
            MessageDict: 构建并已追加进 ``self.messages`` 的消息字典，至少包含 ``role``、``content``、``timestamp``。

        Raises:
            无。

        实现步骤与边界条件:
            1. 构造基础字典：``{"role": role, "content": content, "timestamp": datetime.now(timezone.utc).isoformat()}``。
            2. 分别判断 ``tool_calls``、``tool_call_id``、``name`` 是否 ``is not None``，为真时再写入对应键，
               保持消息字典干净无多余 ``None`` 字段。
            3. 将消息 ``append`` 到 ``self.messages`` 并返回该字典。
        """
        # TODO: 构建消息字典并追加到 self.messages
        raise NotImplementedError("TODO: 实现 ShortTermMemory.add_message")

    def save(self) -> None:
        """将会话数据（``session_id``、``system_prompt``、``running_summary``、``messages``）持久化为 JSON 文件。

        Args:
            无参数。

        Returns:
            None

        Raises:
            OSError: 若目标目录不可写时可能抛出文件 I/O 异常。

        实现步骤与边界条件:
            1. 组装持久化字典 payload，包含 ``session_id``、``system_prompt``、``running_summary``、``messages``。
            2. 使用 ``self.file_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")``
               写入磁盘（Windows 下务必指定 ``encoding="utf-8"`` 与 ``ensure_ascii=False``）。
        """
        # TODO: 将当前短期记忆状态序列化写入 self.file_path
        raise NotImplementedError("TODO: 实现 ShortTermMemory.save")

    def load(self) -> bool:
        """从磁盘加载已有会话历史并恢复内存状态。

        Args:
            无参数。

        Returns:
            bool: 若 ``self.file_path`` 存在并成功恢复，返回 ``True``；若文件不存在，保持初始状态并返回 ``False``。

        Raises:
            json.JSONDecodeError: 若磁盘上的 JSON 文件内容被破坏时可能抛出。

        实现步骤与边界条件:
            1. 先检查 ``if not self.file_path.exists(): return False``。
            2. 调用 ``json.loads(self.file_path.read_text(encoding="utf-8"))`` 读取字典 ``data``。
            3. 使用 ``data.get(...)`` 安全恢复 ``self.system_prompt``、``self.running_summary`` 与 ``self.messages``，
               返回 ``True``。
        """
        # TODO: 从 self.file_path 读取并恢复会话状态
        raise NotImplementedError("TODO: 实现 ShortTermMemory.load")

    def get_trimmed_messages(self, max_tokens: int) -> list[MessageDict]:
        """根据 Token 预算裁剪历史消息（不含 system prompt，仅返回近期历史消息）。

        Args:
            max_tokens (int): 短期历史消息允许占用的最大 Token 预算（如 ``120``、``400``）。

        Returns:
            list[MessageDict]: 按原始时间顺序（从旧到新）排列的裁剪后消息列表。
            保证不会出现孤立的 ``tool`` 消息，且当 ``self.messages`` 非空时至少保留最新一个原子组。

        Raises:
            无；当 ``self.messages`` 为空时直接返回 ``[]``。

        实现步骤与边界条件:
            1. 若 ``not self.messages``，返回 ``[]``。
            2. 调用 ``groups = group_atomic_messages(self.messages)``，保证工具调用与响应整体进退。
            3. 倒序遍历 ``reversed(groups)``，计算每组总 Token（``sum(estimate_message_tokens(m) for m in group)``）：
               - 若 ``selected`` 非空且 ``used_tokens + group_tokens > max_tokens``，立即 ``break`` 停止继续向前纳入；
               - 否则将 ``group`` 加入 ``selected`` 并累加 ``used_tokens``（当 ``selected`` 为空时即使单组超预算也保留最新一组，防止返回空列表）。
            4. 将 ``selected`` 反转回正序（从旧到新）并展平为一维 ``list[MessageDict]`` 返回。
        """
        # TODO: 实现基于原子消息组与 Token 预算的倒序裁剪
        raise NotImplementedError("TODO: 实现 ShortTermMemory.get_trimmed_messages")

    def trim_and_summarize(
        self,
        max_tokens: int,
        summarizer: SummarizerFn,
    ) -> int:
        """对超出 Token 预算的早期消息生成滚动摘要，并从 ``self.messages`` 中移除已归档消息。

        Args:
            max_tokens (int): 保留在短期窗口内的最大 Token 预算。
            summarizer (SummarizerFn): 摘要回调函数，签名为 ``(old_summary: str, dropped_messages: list[MessageDict]) -> str``。

        Returns:
            int: 本次被归档裁剪掉的消息条数；若所有消息均在预算内未发生裁剪，返回 ``0``。

        Raises:
            无主动业务异常（回调函数内部异常将原样透传）。

        实现步骤与边界条件:
            1. 调用 ``kept = self.get_trimmed_messages(max_tokens)`` 获取应保留的尾部近期消息。
            2. 计算前缀被淘汰条数 ``drop_count = len(self.messages) - len(kept)``；若 ``drop_count <= 0``，直接返回 ``0``。
            3. 切片取出 ``dropped = self.messages[:drop_count]``，调用
               ``self.running_summary = summarizer(self.running_summary, dropped)`` 更新滚动摘要。
            4. 将 ``self.messages`` 替换为 ``kept``，并返回 ``drop_count``。
        """
        # TODO: 实现滚动摘要与短期消息列表更新
        raise NotImplementedError("TODO: 实现 ShortTermMemory.trim_and_summarize")


class LongTermMemory:
    """跨会话长期记忆存储（按 user_id 隔离，支持 Upsert 与关键词召回）。"""

    def __init__(self, user_id: str, storage_dir: Path) -> None:
        self.user_id = user_id
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.file_path = self.storage_dir / f"ltm_{user_id}.json"
        self._items: dict[str, MemoryItem] = {}
        self.load()

    def remember(self, key: str, content: str, tags: list[str] | None = None) -> MemoryItem:
        """写入或更新一条长期记忆（Upsert 语义），并立即持久化到磁盘。

        Args:
            key (str): 记忆唯一键（例如 ``"research_topic"``、``"output_format"``）。
            content (str): 记忆正文内容。
            tags (list[str] | None, optional): 检索标签列表，默认为 ``None``（内部应转为空列表 ``[]``）。

        Returns:
            MemoryItem: 新建或覆盖更新后的 ``MemoryItem`` 实例（包含最新 UTC ``updated_at`` 时间戳）。

        Raises:
            无。

        实现步骤与边界条件:
            1. 构造 ``MemoryItem(key=key, content=content, tags=list(tags or []))``（自动生成最新 ``updated_at``）。
            2. 存入 ``self._items[key] = item``（相同 ``key`` 自动覆盖即实现 Upsert）。
            3. 调用 ``self.save()`` 立即落盘，并返回 ``item``。
        """
        # TODO: 创建/更新 MemoryItem，存入 self._items[key]，调用 self.save() 并返回
        raise NotImplementedError("TODO: 实现 LongTermMemory.remember")

    def recall(self, key: str) -> MemoryItem | None:
        """按 ``key`` 精确查询长期记忆。

        Args:
            key (str): 记忆唯一键。

        Returns:
            MemoryItem | None: 命中时返回对应 ``MemoryItem``，不存在时返回 ``None``。

        Raises:
            无。

        实现步骤与边界条件:
            1. 直接返回 ``self._items.get(key)``。
        """
        # TODO: 返回对应的 MemoryItem 或 None
        raise NotImplementedError("TODO: 实现 LongTermMemory.recall")

    def search(self, query: str, limit: int = 5) -> list[MemoryItem]:
        """根据关键词在 ``key``、``content``、``tags`` 中检索相关长期记忆（不区分大小写）。

        Args:
            query (str): 查询文本，例如 ``"EEG research"`` 或 ``"EEG 论文对比"``。
            limit (int, optional): 最多返回的记忆条数，默认为 ``5``。

        Returns:
            list[MemoryItem]: 按匹配分数降序排列的记忆列表（得分 ``> 0``，长度 ``<= limit``）；
            当 ``query`` 为空或 ``limit <= 0`` 时返回 ``[]``。

        Raises:
            无。

        实现步骤与边界条件:
            1. 将 ``query.strip().lower().split()`` 拆分为关键词列表；若为空或 ``limit <= 0`` 返回 ``[]``。
            2. 对 ``self._items.values()`` 中每条记忆，拼接小写检索语料
               ``haystack = f"{item.key} {item.content} {' '.join(item.tags)}".lower()``，
               统计命中的关键词个数作为 ``score``。
            3. 仅保留 ``score > 0`` 的条目，按 ``(score, item.updated_at)`` 降序排序并截取 ``[:limit]`` 返回。
        """
        # TODO: 实现简单的关键词匹配召回
        raise NotImplementedError("TODO: 实现 LongTermMemory.search")

    def save(self) -> None:
        """将当前用户的全部长期记忆序列化写入 ``self.file_path``。

        Args:
            无参数。

        Returns:
            None

        Raises:
            OSError: 目标路径不可写时可能抛出 I/O 异常。

        实现步骤与边界条件:
            1. 将 ``self._items`` 转换为可序列化字典，例如
               ``{k: asdict(v) for k, v in self._items.items()}``（或记录列表）。
            2. 调用 ``self.file_path.write_text(json.dumps(..., ensure_ascii=False, indent=2), encoding="utf-8")``。
        """
        # TODO: 将 self._items 序列化写入 self.file_path（提示：用 asdict(item)）
        raise NotImplementedError("TODO: 实现 LongTermMemory.save")

    def load(self) -> None:
        """从 JSON 文件加载已有长期记忆（文件不存在时保持空字典）。

        Args:
            无参数。

        Returns:
            None

        Raises:
            json.JSONDecodeError: JSON 文件格式损坏时抛出。

        实现步骤与边界条件:
            1. 若 ``not self.file_path.exists()`` 已提前返回，无需报错。
            2. 读取 UTF-8 JSON 数据，将每条字典通过 ``MemoryItem(**item_data)`` 还原写入 ``self._items[key]``，
               确保结构与 ``save()`` 严格对称。
        """
        # TODO: 读取 self.file_path 并还原 self._items
        if not self.file_path.exists():
            return
        raise NotImplementedError("TODO: 实现 LongTermMemory.load")


class AgentMemoryFacade:
    """组合短期记忆与长期记忆，生成可直接传给 LLM 的 messages 列表。"""

    def __init__(self, short_term: ShortTermMemory, long_term: LongTermMemory) -> None:
        self.short_term = short_term
        self.long_term = long_term

    def build_prompt_messages(
        self,
        current_query: str,
        *,
        max_history_tokens: int = 400,
        top_k_memories: int = 3,
    ) -> list[MessageDict]:
        """组装发给 LLM 的完整消息列表（System Prompt + 长期记忆 + 滚动摘要 + 裁剪后的短期历史）。

        Args:
            current_query (str): 当前用户提问，用于触发长期记忆相关性召回。
            max_history_tokens (int, optional): 短期历史消息的最大 Token 预算，默认为 ``400``。
            top_k_memories (int, optional): 最多召回注入的长期记忆条数，默认为 ``3``。

        Returns:
            list[MessageDict]: 可直接提交给 LLM Chat API 的消息列表，首条消息固定为
            ``{"role": "system", "content": merged_system}``，后续紧跟裁剪后的近期短期消息。

        Raises:
            无。

        实现步骤与边界条件:
            1. 调用 ``recalled = self.long_term.search(current_query, limit=top_k_memories)`` 召回相关长期记忆。
            2. 分段构建系统提示词片段列表 ``sections = [self.short_term.system_prompt]``：
               - 若 ``recalled`` 非空，追加一段包含每条记忆 ``key`` 与 ``content`` 的文本块；
               - 若 ``self.short_term.running_summary`` 非空，追加一段历史滚动摘要块；
               - 用 ``"\\n\\n".join(sections)`` 合并为 ``merged_system``。
            3. 调用 ``trimmed_history = self.short_term.get_trimmed_messages(max_history_tokens)``。
            4. 返回 ``[{"role": "system", "content": merged_system}, *trimmed_history]``。
        """
        # TODO: 组装系统提示词、长期记忆、滚动摘要与短期历史消息
        raise NotImplementedError("TODO: 实现 AgentMemoryFacade.build_prompt_messages")


def simple_rule_summarizer(old_summary: str, dropped_messages: list[MessageDict]) -> str:
    """示例摘要函数（离线可用，后续可替换为真实 LLM 摘要调用）。"""
    highlights: list[str] = []
    for msg in dropped_messages:
        role = msg.get("role", "unknown")
        content = str(msg.get("content", "")).strip()
        if role in {"user", "assistant"} and content:
            highlights.append(f"{role}: {content[:40]}")
    new_part = " | ".join(highlights)
    if old_summary and new_part:
        return f"{old_summary} || {new_part}"
    return old_summary or new_part


def _run_self_check() -> None:
    """本地自检脚本：完成所有 TODO 后运行以验证核心功能。"""
    tmp_dir = Path(__file__).parent / ".tmp_memory_test"
    tmp_dir.mkdir(exist_ok=True)

    # 1. Token 估算基础检查
    en_tokens = estimate_text_tokens("Hello world, this is an agent memory test.")
    zh_tokens = estimate_text_tokens("你好，这是关于脑电语义解码的多轮记忆测试。")
    assert en_tokens > 0 and zh_tokens > 0, "非空文本 Token 估算应大于 0"
    assert estimate_text_tokens("") == 0, "空字符串 Token 估算应为 0"

    # 2. 短期记忆 + 原子工具消息组保护 + 持久化
    stm = ShortTermMemory(session_id="demo_01", storage_dir=tmp_dir)
    stm.add_message("user", "第一轮问题：介绍一下 EEG Semantic Decoding 的常见数据集。")
    stm.add_message("assistant", "常见数据集包括 ZuCo、ZuCo 2.0 和 Narratives 等。")
    stm.add_message("user", "帮我检索 2025 年最新综述。")
    stm.add_message(
        "assistant",
        "",
        tool_calls=[{"id": "call_1", "name": "search_papers", "arguments": '{"q": "EEG"}'}],
    )
    stm.add_message("tool", "找到论文 A（2025）和论文 B（2025）。", tool_call_id="call_1", name="search_papers")
    stm.add_message("assistant", "最新综述重点讨论了扩散模型与大语言模型对齐方法。")
    stm.add_message("user", "请把它们整理成对比表格。")
    stm.save()

    # 模拟进程重启后重新加载
    stm_reloaded = ShortTermMemory(session_id="demo_01", storage_dir=tmp_dir)
    assert stm_reloaded.load() is True, "应能成功从磁盘加载会话"
    assert len(stm_reloaded.messages) == 7, "重新加载后消息数量应一致"

    # 严格预算裁剪：确保不出现孤立 tool 消息
    trimmed = stm_reloaded.get_trimmed_messages(max_tokens=120)
    assert len(trimmed) >= 1, "裁剪后至少保留最新消息"
    assert trimmed[0]["role"] != "tool", "裁剪后的首条消息绝不能是孤立的 tool 响应！"

    # 滚动摘要测试
    dropped_count = stm_reloaded.trim_and_summarize(max_tokens=120, summarizer=simple_rule_summarizer)
    assert dropped_count > 0 and stm_reloaded.running_summary, "超出预算时应触发摘要并更新 running_summary"

    # 3. 长期记忆 Upsert 与关键词召回
    ltm = LongTermMemory(user_id="student_01", storage_dir=tmp_dir)
    ltm.remember("research_topic", "EEG Semantic Decoding with Pretrained LLMs", tags=["eeg", "research"])
    ltm.remember("output_format", "先给英文摘要再给中文对比表格", tags=["format"])
    ltm.remember("output_format", "直接输出中文 Markdown 对比表格", tags=["format", "markdown"])
    assert ltm.recall("output_format") is not None
    assert "Markdown" in ltm.recall("output_format").content, "相同 key 应执行 Upsert 更新"

    # 模拟跨会话重新加载长期记忆
    ltm_reloaded = LongTermMemory(user_id="student_01", storage_dir=tmp_dir)
    recalled = ltm_reloaded.search("EEG research", limit=2)
    assert len(recalled) >= 1 and recalled[0].key == "research_topic"

    # 4. 统一门面组装
    facade = AgentMemoryFacade(short_term=stm_reloaded, long_term=ltm_reloaded)
    prompt_msgs = facade.build_prompt_messages("EEG 论文对比", max_history_tokens=150)
    assert prompt_msgs[0]["role"] == "system"
    assert "EEG Semantic Decoding" in prompt_msgs[0]["content"], "系统提示词中应注入相关长期记忆"

    print("🎉 Day 44 所有自检全部通过！")
    print(f"最终组装消息数：{len(prompt_msgs)}")
    print(f"System Prompt 预览：\n{prompt_msgs[0]['content']}\n")


if __name__ == "__main__":
    try:
        _run_self_check()
    except NotImplementedError as exc:
        print(f"尚未完成全部练习：{exc}")
        print("请打开 memory_manager.py，依次完成所有 `# TODO:` 后再次运行。")
