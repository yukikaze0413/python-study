# Day 25 学习笔记｜12 月 29 日：Prompt Engineering 与模板化设计

> **日期**：2026.12.30

## 1. 今日学会的核心知识点

- System / User / Assistant 角色分工与分隔符防注入：
- 指令约束、格式约束与反幻觉提示设计：
- Few-shot Prompting 实践要点：
- Prompt 模板化（`PromptTemplate`）的好处：

## 2. V1 / V2 / V3 论文摘要 A/B 对比记录

| 样本 | Prompt 版本 | 结构命中(x/5) | 是否编造局限性 | Token 消耗 | 主观质量评价 |
|---|---|---|---|---|---|
| eeg_decoding_full | v1-naive | | | | |
| eeg_decoding_full | v2-structured | | | | |
| eeg_decoding_full | v3-few-shot | | | | |
| rag_short_no_limitation | v1-naive | | | | |
| rag_short_no_limitation | v2-structured | | | | |
| rag_short_no_limitation | v3-few-shot | | | | |

## 3. 仍然模糊 / 卡壳的地方

- 

## 4. 报错与解决记录表

| 报错信息 | 出现场景 | 根因分析 | 解决方案 |
|---|---|---|---|
| | | | |

## 5. Git Commit 记录

- Commit Hash / Message：

## 6. 明日待办（Day 39：结构化输出）

- [ ] 复习 Pydantic v2 的 `BaseModel`、`Field` 与 `model_validate_json`
- [ ] 思考如何把今天 Markdown 形式的论文摘要升级为强类型 JSON Schema 输出
