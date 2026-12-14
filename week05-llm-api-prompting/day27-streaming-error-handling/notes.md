# Day 27 学习笔记｜12 月 31 日：流式输出（SSE）、超时重试与错误处理

> **日期**：2027.01.01

## 1. 今日学会的核心知识点

- Streaming 机制与 TTFT 首字延迟：
- SSE（Server-Sent Events）帧格式规范：
- 可重试异常 vs. 不可重试异常划分清单：
- 指数退避 + 随机抖动（Exponential Backoff + Jitter）与避免重试放大：

## 2. 实验与故障测试记录

- 在线流式实测 TTFT 与总耗时：
- 超时测试（例如设置 `timeout_seconds=0.01`）观察结果：
- 故障注入 4 项测试结果：

## 3. 仍然模糊 / 卡壳的地方

- 

## 4. 报错与解决记录表

| 报错信息 | 出现场景 | 根因分析 | 解决方案 |
|---|---|---|---|
| | | | |

## 5. Git Commit 记录

- Commit Hash / Message：

## 6. 明日待办（Day 41：LLM 应用综合练习）

- [ ] 复习第 4 周 FastAPI 路由、依赖注入（`Depends`）、`StreamingResponse` 与自定义异常处理器
- [ ] 把 Day 37–40 的能力整合成一个完整的 FastAPI 论文摘要服务
