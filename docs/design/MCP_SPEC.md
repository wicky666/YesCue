# 本地 MCP · 契约草案 v0.1

优先以 Codex 作为真实客户端。STDIO 由客户端启动本地命令，凭据按客户端安全注入，stdout 仅写协议消息。开发时锁定官方 Python SDK 发行版，记录客户端及 initialize 协商版本。先完成初始化与 tools/list，再用 tools/call 验证。参考 [Tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) 和 [Transports](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)。

**商业边界（D025）：** 初期本地 STDIO；未来云端按所选 MCP 协议版本实现 Streamable HTTP、**标准 OAuth**（资源服务器元数据发现 + Token 校验），不自造认证协议。详见 ADR-07。

## 本地开源版 vs 商业云端版

| 能力 | 本地开源版 | 商业云端版（另批） |
| --- | --- | --- |
| Transport | STDIO | Streamable HTTP |
| 身份认证 | 本地用户 / 配对凭证 | OAuth |
| 数据范围 | 本地价值库 | 个人、团队、授权公共网络 |
| 权限控制 | 基础 read / request_write + 逐笔批准 | Scope + RBAC |
| 调用限制 | 本地控制 | Rate Limiting |
| 使用量统计 | 可选 | 必须 |
| 服务计费 | 无 | Quota / Billing |
| 审计 | 本地日志 | 完整操作审计 |

### Scope 划分（目标；本地可粗映射）

`objects:read` · `endorsements:read` · `endorsements:write` · `profile:read` · `discovery:read` · `graph:read` · `analytics:read`

读权限**不自动**包含写赞、撤回或公开分享。每个 Agent 可独立权限、调用额度与授权生命周期（云端强制；本地先做凭证级 read/write）。

### 可解释性（D024）

发现 / 画像类工具成功响应须带 `algorithm_version`、`data_scope`、可读 `explanation`（或条目级说明）及样本/支持信息；不足时用 `status`/`unavailable`，禁止只返回裸分数。

## 六个工具（P2 个人发现已纳入）

[JSON Schema](mcp-tools.json) 是校验单个输入或成功输出样本的 Draft 2020-12 文档。按 `properties[tool].properties.inputSchema` 或 `outputSchema` 取分支，发布前将本地 $ref 按根 $defs 递归展开为独立对象，禁止把外层测试信封传给客户端。服务端启用 UUID、时间和 URL 严格校验。所有工具禁止额外字段，身份、来源写入值和共享范围由服务端控制。

| 工具 | 输入与成功结果 | 权限、副作用与主要错误 |
| --- | --- | --- |
| yescue_endorse | object_id 或 url 二选一，expected_version、idempotency_key，维度和理由可选。返回关系 ID、提交版本、当前状态、是否重放 | request_write 加逐次批准。创建、覆盖或恢复本 Agent 的关系。歧义 OBJECT_UNRESOLVED、版本 CONFLICT |
| yescue_revoke | endorsement_id、expected_version、idempotency_key，返回同上 | request_write 加逐次批准。仅撤回自己受托写入的关系。其他来源 FORBIDDEN |
| yescue_get | endorsement_id → 单条 record，含对象、来源、维度、理由、状态和时间 | read，本人含已撤回，越界或不存在统一 NOT_FOUND |
| yescue_search | 可选 object_id、q、dimension、source_type、status、from、to、limit、cursor → items、next_cursor、as_of | read，只读，坏游标 INVALID_CURSOR |
| yescue_get_profile | 可选 source_type、from、to → 主题、语言、月份、缺失、样本、证据、范围、时间和算法版本 | read，只读，全量聚合，空集返回 0 和空数组，非法时间 INVALID_ARGUMENT |
| yescue_discover | 可选 mode（auto\|personal\|collaborative）、limit、created_within_days（默认 30）、max_stars（默认 500）、prefer_indie、commercial_research、min_score、min_similarity → status、mode、items、similar_peers?、query?、unavailable | read。`personal`：`data_scope=personal_match`。`collaborative`：授权同伴 Jaccard/Cosine，`data_scope=authorized_peers`，无 LLM。`auto`：有同伴则协同。缺画像 / Token / 同伴 / 候选时 status 明示。**禁止**伪造未授权群体共识 |

单条与聚合无分页。search 默认 active，limit 默认 20，上限 100。q 对标题、URL、理由执行转义后的字面子串匹配，各条件 AND，时间按 occurred_at 的 UTC [from,to)，from 必须早于 to。按 updated_at、ID 降序，游标绑定主体、筛选、末行键和数据修订号，采用本地签名防篡改。授权或数据变化使游标失效，客户端重查首页。只对命中行展示必要证据。

## 写入顺序

1. 检查凭据和 scope、参数、归属与幂等键。新建 expected_version=0，已有记录必须传当前正版本。写入省略维度默认 general，省略理由清空。覆盖前在确认页显示替换后的完整内容。
2. 首次请求仅建立 5 分钟待确认记录，返回 `APPROVAL_REQUIRED` 与 request_id。Web 本人查看已配对客户端、目标、版本及内容，批准或拒绝。未批准时禁止写对象、关系或历史。每个客户端待批数限 5，可撤销授权。拒绝或过期清除负载。
3. 用户批准后，以相同键和相同参数重试。事务内重新验证授权、摘要、对象解析和版本，原子消费批准并写入。审批后改参、换 Agent、发生冲突均不得套用原批准。完成后清理待批内容。已完成同键重放返回原结果定位与当前状态，不恢复已撤回关系。读工具无审批流程。
4. 成功返回 `structuredContent`，并提供等价 JSON 文本。可预期业务失败用 `isError=true` 和文本 JSON，结构见 [REST 错误表](API_SPEC.md)。客户端按错误码提示，禁止自动批准或无限重试。未知工具、非法协议封包等由 SDK 返回 JSON-RPC 错误。只读提示仅作 UI 信息。

## 契约样本

以下合成 ID 仅用于格式测试。实际调用时 arguments 为 inputSchema 对应的值。

```json
{"yescue_endorse":{"inputSchema":{"object_id":"00000000-0000-4000-8000-000000000001","expected_version":0,"dimensions":["worth_studying"],"reason":"验证离线导入","idempotency_key":"00000000-0000-4000-8000-000000000002"}}}
```

```json
{"yescue_endorse":{"outputSchema":{"endorsement_id":"00000000-0000-4000-8000-000000000003","result_version":1,"status":"active","replayed":false}}}
```

```json
{"yescue_search":{"inputSchema":{"source_type":"user_directed_agent","dimension":"worth_studying","limit":10}}}
```

`yescue_discover` 支持个人匹配与授权同伴协同过滤（图示：你 ↔ 用户 B/C ↔ 项目）。同伴语料经 REST `POST /v1/discovery/peers` 写入；MCP 暂不提供 peer 写工具。`get_value_consensus`、`get_discoverer_rank`、`get_interest_trends` 等仍需更大规模授权网络；响应 `unavailable` / `insufficient_peers` 会列出原因。见 [AGENT_CAPABILITIES](../intent/AGENT_CAPABILITIES.md)。

## Phase E · D028 更新

六工具名称保持不变。连接默认 read，request_write 必须明确勾选。请求 ID 是不透明字符串，服务器绑定 owner、writer、operation、key。批准后仅允许相同请求、同版本、有效期内重试。旧二段编号冲突返回 409。拒绝或过期需新动作。客户端示例只显示变量名。yescue_discover 交回 source_kind、effective_filters、ignored_filters。个人查询需要允许向 GitHub 发送主题。未核验同伴不可用，明确协同请求返回不足，不得改写为人群共识。
