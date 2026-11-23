"""Day 64 练习脚手架：Agent Memory 基础（短期记忆、长期记忆与 Token 预算裁剪）

运行方式：
    python memory_manager.py

说明：
    请依次完成标记了 `# TODO:` 的函数与方法，完成后运行本文件验证自检断言。
    原则：先独立实现，再对照报错调试，不要跳过边界条件。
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

    要求：
    - 空字符串返回 0。
    - 区分 ASCII 字符与非 ASCII 字符（如中文）：
      * 建议启发式：ASCII 字符按约 4 字符 ≈ 1 token，非 ASCII 字符按约 1 字符 ≈ 1.5 token（向上取整）。
    - 非空文本至少返回 1。

    提示：
    - 可以遍历字符判断 `ord(ch) < 128` 统计 `ascii_count` 与 `non_ascii_count`。
    - 若本地安装了 `tiktoken`，也可以作为可选增强，但请保证未安装时也能正常运行。
    """
    # TODO: 实现中英文混合 Token 估算逻辑
    raise NotImplementedError("TODO: 实现 estimate_text_tokens")


def estimate_message_tokens(message: MessageDict) -> int:
    """估算单条消息（含 role、content 及可选 tool_calls）的 Token 占用。

    提示：
    - 每条消息建议额外计入 4 token 的固定格式开销（role/分隔符等）。
    - 如果 `content` 是字符串，计入其估算 token。
    - 如果存在 `tool_calls`，可将其 JSON 序列化后计入估算 token。
    """
    # TODO: 计算单条消息的总 Token 估算值
    raise NotImplementedError("TODO: 实现 estimate_message_tokens")


def group_atomic_messages(messages: list[MessageDict]) -> list[list[MessageDict]]:
    """将消息列表拆分为不可分割的原子消息组，保护 tool_calls 与 tool 响应配对。

    规则：
    - 若某条消息满足 `role == "assistant"` 且包含非空 `tool_calls`，
      则必须将它与紧跟其后的所有 `role == "tool"` 消息归为同一组。
    - 其他消息各自成组（长度为 1 的列表）。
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

        提示：
        - 基础字段包含 `role`、`content`、`timestamp`（ISO 字符串）。
        - 仅在对应可选参数不为 None 时写入 `tool_calls`、`tool_call_id`、`name`。
        - 追加完成后别忘了把消息放入 `self.messages`。
        """
        # TODO: 构建消息字典并追加到 self.messages
        raise NotImplementedError("TODO: 实现 ShortTermMemory.add_message")

    def save(self) -> None:
        """将会话数据（session_id、system_prompt、running_summary、messages）保存为 JSON 文件。

        提示：
        - 使用 `encoding="utf-8"` 和 `ensure_ascii=False, indent=2` 方便肉眼检查中文内容。
        """
        # TODO: 将当前短期记忆状态序列化写入 self.file_path
        raise NotImplementedError("TODO: 实现 ShortTermMemory.save")

    def load(self) -> bool:
        """从磁盘加载已有会话历史。

        返回值：
        - 若文件存在并成功加载，恢复 `system_prompt`、`running_summary`、`messages` 并返回 True。
        - 若文件不存在，保持初始状态并返回 False。
        """
        # TODO: 从 self.file_path 读取并恢复会话状态
        raise NotImplementedError("TODO: 实现 ShortTermMemory.load")

    def get_trimmed_messages(self, max_tokens: int) -> list[MessageDict]:
        """根据 Token 预算裁剪历史消息（不包含 system prompt，仅返回近期历史消息）。

        要求：
        1. 使用 `group_atomic_messages(self.messages)` 保证 tool_calls 与 tool 响应不被拆散。
        2. 从最新消息组开始往前累加 Token，直到下一个组会导致总 Token 超过 `max_tokens`。
        3. 返回结果必须保持原始时间顺序（从旧到新）。
        4. 边界保护：如果最新的一组消息本身就超过 `max_tokens`，至少保留最新一组（避免返回空列表丢失用户刚说的话）。
        """
        # TODO: 实现基于原子消息组与 Token 预算的倒序裁剪
        raise NotImplementedError("TODO: 实现 ShortTermMemory.get_trimmed_messages")

    def trim_and_summarize(
        self,
        max_tokens: int,
        summarizer: SummarizerFn,
    ) -> int:
        """对超出 Token 预算的早期消息生成滚动摘要，并从 `self.messages` 中移除已摘要消息。

        参数：
        - max_tokens: 保留在短期窗口内的最大 Token 预算。
        - summarizer: 回调函数 `(old_summary, dropped_messages) -> new_summary`。

        返回值：
        - 被归档裁剪掉的消息条数（若未发生裁剪，返回 0）。

        提示：
        - 先调用 `self.get_trimmed_messages(max_tokens)` 得到保留列表 `kept`。
        - 计算前面被裁掉的消息切片 `dropped = self.messages[: len(self.messages) - len(kept)]`。
        - 若 `dropped` 非空，更新 `self.running_summary = summarizer(self.running_summary, dropped)`，
          并将 `self.messages = kept`。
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
        """写入或更新一条长期记忆（Upsert），并立即持久化到磁盘。"""
        # TODO: 创建/更新 MemoryItem，存入 self._items[key]，调用 self.save() 并返回
        raise NotImplementedError("TODO: 实现 LongTermMemory.remember")

    def recall(self, key: str) -> MemoryItem | None:
        """按 key 精确查询长期记忆。"""
        # TODO: 返回对应的 MemoryItem 或 None
        raise NotImplementedError("TODO: 实现 LongTermMemory.recall")

    def search(self, query: str, limit: int = 5) -> list[MemoryItem]:
        """根据关键词在 key、content、tags 中检索相关长期记忆（不区分大小写）。

        提示：
        - 可以将 `query` 按空格分词，统计每条记忆命中的关键词个数（或子串匹配），
          按匹配分数降序返回前 `limit` 条（分数为 0 的不返回）。
        """
        # TODO: 实现简单的关键词匹配召回
        raise NotImplementedError("TODO: 实现 LongTermMemory.search")

    def save(self) -> None:
        """将所有长期记忆写入 JSON 文件。"""
        # TODO: 将 self._items 序列化写入 self.file_path（提示：用 asdict(item)）
        raise NotImplementedError("TODO: 实现 LongTermMemory.save")

    def load(self) -> None:
        """从 JSON 文件加载已有长期记忆（文件不存在时保持空字典）。"""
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
        """组装发给 LLM 的完整消息列表。

        要求：
        1. 从 `self.long_term.search(current_query, limit=top_k_memories)` 召回相关长期记忆。
        2. 拼接最终的 system prompt：基础 `system_prompt` + 召回的长期记忆（若有） + `running_summary`（若有）。
        3. 调用 `self.short_term.get_trimmed_messages(max_history_tokens)` 获取裁剪后的短期历史。
        4. 返回 `[{"role": "system", "content": merged_system}, *trimmed_history]`。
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

    print("🎉 Day 64 所有自检全部通过！")
    print(f"最终组装消息数：{len(prompt_msgs)}")
    print(f"System Prompt 预览：\n{prompt_msgs[0]['content']}\n")


if __name__ == "__main__":
    try:
        _run_self_check()
    except NotImplementedError as exc:
        print(f"尚未完成全部练习：{exc}")
        print("请打开 memory_manager.py，依次完成所有 `# TODO:` 后再次运行。")
