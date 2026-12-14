# 第 6 周验收核查清单（Day 42）

> 请逐项实测并打勾，所有核心条目完成后再填写 `../week_review.md`。

---

## 1. 独立的 LLM Client（Day 37）

- [ ] API Key / Base URL / Model 全部通过 `.env` 或环境变量读取，代码中无硬编码密钥
- [ ] 客户端实例在初始化时创建一次并复用（非每次请求新建）
- [ ] `LLMClient` 保持无状态，不把用户对话历史保存在实例属性中
- [ ] 对外返回统一响应对象（含 `content`、`finish_reason`、`usage`、`latency_ms`）
- [ ] 日志输出已对 API Key 做脱敏处理

## 2. Prompt 模板能力（Day 38）

- [ ] Prompt 与业务逻辑分离（存放在独立模块，带版本标识）
- [ ] 支持模板变量完整性校验（缺少必填变量立即抛出 `ValueError`）
- [ ] 使用分隔符（如 `<paper>...</paper>`）包裹用户输入，降低提示词注入风险
- [ ] 已完成 V1 / V2 / V3（Few-shot）至少 2 篇论文样本的 A/B 质量对比并记录结论

## 3. 结构化 JSON 输出与校验（Day 39）

- [ ] 使用 Pydantic v2 定义论文抽取 Schema，并动态导出 JSON Schema 注入 Prompt
- [ ] 能清洗模型输出中的 ```` ```json ... ``` ```` 代码块及前后无关说明文字
- [ ] 校验失败时触发带错误详情的自动修复循环（Repair Loop），并限制最大重试次数
- [ ] 已通过 4 类坏输入离线测试（代码块包裹、截断 JSON、缺失必填字段、类型/范围错误）

## 4. 流式输出与错误处理（Day 40）

- [ ] 支持 `stream=True` 逐块产出文本，并安全跳过 `choices` 为空或 `delta.content is None` 的分块
- [ ] 实现了标准 SSE 帧格式（`data: ...\n\n` 与结束帧 `data: [DONE]\n\n`）
- [ ] 显式区分可重试异常（超时 / 连接错误 / 429 / 5xx）与不可重试异常（400 / 401 / 403 / 404）
- [ ] 实现了指数退避 + 随机抖动重试，且关闭 SDK 内置隐式重试避免重试放大
- [ ] 明确设置了超时参数（`httpx.Timeout`）并通过故障注入测试

## 5. FastAPI 服务集成与日志（Day 41–42）

- [ ] `GET /health` 正常返回服务状态
- [ ] `POST /api/v1/summarize` 支持结构化论文摘要并返回 `X-Request-ID`、Token 用量与耗时
- [ ] `POST /api/v1/summarize/stream` 支持 SSE 实时流式推送（`curl -N` 验证逐字输出）
- [ ] 上游限流（429）、超时（504）、模型输出非法（502）、参数不合法（422）均返回规范 HTTP 状态码
- [ ] 请求日志记录 `request_id`、`latency_ms`、`total_tokens` 及错误详情

## 6. 自动化测试与仓库整洁（Day 42）

- [ ] `pytest week05-llm-api-prompting/day28-llm-service-testing/test_llm_service.py -v` 离线测试全部通过
- [ ] 至少完成 1 次真实 API 在线冒烟测试（`RUN_LIVE_LLM_TESTS=1` 或手动 Swagger 验证）
- [ ] `git status` 检查确认 `.env` 未被追踪，无临时调试垃圾文件
- [ ] 已提交代码并更新 `../week_review.md`
