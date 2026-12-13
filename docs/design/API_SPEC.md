# REST 约定 · /v1

本地提案。Web 通过同源代理访问。除会话配对外要求本人有效会话，写入校验 Origin 与 CSRF，JSON 请求拒绝额外字段，响应 Cache-Control: no-store。禁止传入 owner、writer、行为主体或写入来源。字段类型与[工具 Schema](mcp-tools.json)共享，成功直接返回 JSON，时间用 UTC，ID 用 UUID。生成 OpenAPI 与 TypeScript 类型属于 P1-04/06。

## 与 MCP 共用的用例

| 路由 | 参数与 200 响应 |
| --- | --- |
| POST /endorsements | JSON 等同 endorse 输入。服务端从会话生成 human_direct。已存在时全量替换本人同来源判断 |
| POST /endorsements/{id}/revoke | revoke 输入去掉路径 ID。本人可撤回 human_direct 或受托记录，原生 Star 只由导入结算 |
| GET /endorsements/{id} | get 输出。只读本人记录 |
| GET /endorsements | search 输入映射为查询参数，输出 search 页。URL 编码过滤值，limit 转整数 |
| GET /profile | get_profile 参数映射为查询参数，输出同名聚合 |
| GET /discover | 查询参数：`mode`（`auto`\|`personal`\|`collaborative`，默认 `auto`）、`limit`、`created_within_days`（默认 30）、`max_stars`（默认 500）、`prefer_indie`、`commercial_research`、`min_score`、`min_similarity`（协同默认 0.05）。`personal`：排除已知；GitHub Search + 主题 Jaccard；`algorithm_version=discover-personal-v2`、`data_scope=personal_match`。`collaborative`：对授权同伴语料做 Jaccard/Cosine，推荐同伴有、本人无的对象；`algorithm_version=discover-collaborative-v1`、`data_scope=authorized_peers`；含 `similar_peers`。`auto`：有有效同伴则协同，否则个人。**禁止**伪造未授权群体支持数；无 LLM |
| GET /graph | 查询参数：`min_similarity`、`object_limit`。二分图：`nodes`（person/object）、`edges`、`similar_peers`、`early_items`（同伴有、本人无）。`algorithm_version=graph-v1`。无 LLM |

写入响应均与 [MCP](MCP_SPEC.md) 相同。REST 和 MCP 对相同主体与条件的读取应一致，比较时固定时钟。Web 的直接操作和 MCP 的委托分别占一条来源记录。

## Web 管理用例

| 路由 | 输入 → 成功响应 | 约束 |
| --- | --- | --- |
| POST /session | {code} → 200 {csrf_token,expires_at} 和会话 Cookie | 配对码一次有效，5 分钟失效，连续 5 次失败后换码 |
| DELETE /session | 无 → 204 | 失效会话 |
| POST /clients | {name,request_write:boolean} → 201 {id,secret,expires_at} | 本人再次确认，密钥只显示一次，默认 read |
| GET /clients · DELETE /clients/{id} | 列表 {items:[{id,name,scopes,expires_at}]} 或 204 | 最多 10 个有效客户端，撤销时作废待批请求 |
| GET /approvals | {items:[{request_id,client_id,operation,target,before,after,expires_at}]} | 仅本人有效待批。before/after 为 record 的相关字段，新增 before=null |
| POST /approvals/{id} | {decision:approve 或 deny} → 200 {state} | 两次相同决定返回原状态，冲突返回 409。批准后需原请求重试 |
| GET /github/account | 无 → 200 {login,provider_subject,scope} | 只读预览本人和 public_repositories 范围 |
| POST /imports/github | {idempotency_key,confirmed_subject} → 202 {run_id,status} | 对照 GET /user，拒绝切换账户。同键复用批次，活动批次冲突 409 |
| GET /imports/github/{id} | 无 → 200 {run_id,status,page,counts,error_code,retry_at,started_at,finished_at} | 每 2 秒轮询到终态。counts 包含 seen、created、updated、unchanged、skipped、revoked、unresolved，重试不得重复累加 |
| POST /imports/github/{id}/cancel | 空对象 → 200 {run_id,status} | 终态重放只返回当前状态 |
| POST /me/export | 空对象 → 200 JSON 附件 {schema_version,exported_at,identities,objects,aliases,endorsements,dimensions,values,history,imports} | 仅本人，单次一致性快照。只含数据字典允许导出的字段 |
| DELETE /endorsements/{id} | If-Match 为带引号的版本 → 204 | 本地记录删除，二次确认，版本过期 409。缺失和越界均 404 |
| DELETE /me | 本机新配对码于 X-Confirm-Code → 204 | 本地本人清空，须独占数据目录，其他连接占用返回 BUSY。成功后重新配对 |
| GET /discovery/peers | 无 → 200 `{items:[{peer_id,peer_key,display_label,consent_note,object_count,expires_at,revoked_at?}]}` | 仅本人授权同伴语料列表 |
| POST /discovery/peers | `{peer_key,display_label,consent_note,consent_confirmed:true,objects:[{github_repo_id,full_name?,html_url?}],expires_at?}` → 200 peer 摘要 | 须 `consent_confirmed=true` 与非空 `consent_note`；同 `(owner,peer_key)` 全量替换对象集；禁止无同意爬取他人私库 |
| DELETE /discovery/peers/{peer_id} | 无 → 200 `{status:"revoked"}` | 软撤销；协同过滤立即排除 |

## 错误与交接

错误体 `{"error":{"code":"CONFLICT","message":"请重新读取当前版本","request_id":"…","retryable":false}}`。限流可增加 retry_at，审批错误使用待批 ID。禁止回显原始请求和外部错误正文。

| HTTP | code | 处理 |
| --- | --- | --- |
| 400 / 422 | INVALID_CURSOR / INVALID_ARGUMENT | 从首页重查或修正参数 |
| 401 / 403 | UNAUTHENTICATED / FORBIDDEN | 重新配对或退出。越界资源隐藏存在性 |
| 404 | NOT_FOUND | 关闭旧详情并刷新 |
| 409 | CONFLICT、IDEMPOTENCY_CONFLICT、OBJECT_UNRESOLVED、IMPORT_ACTIVE | 重读、纠正键或选择已导入对象 |
| 429 / 503 | RATE_LIMITED / BUSY、UPSTREAM_UNAVAILABLE | 按 retry_at 或有限退避重试，保持原键 |
| 500 | INTERNAL | 记录脱敏请求号，检查提交状态 |
| MCP 专用 | APPROVAL_REQUIRED、APPROVAL_DENIED、APPROVAL_EXPIRED | 待批准时引导用户确认，拒绝或过期终止 |

示例先 `GET /v1/endorsements?source_type=native_star&limit=1`，将返回的 `items[0].object.object_id` 用于 POST /v1/endorsements，正文按 [MCP 样本](MCP_SPEC.md) 的输入对象生成新键。按响应 endorsement_id 查询并核对 human_direct，同时原 Star 仍可查询。

## Phase E · D028 接口增量（优先于上文）

所有新增路由均在 /v1，使用同一回环、会话、写 Origin 与 CSRF。主体由服务器决定。

- POST /objects/resolve-github 接受 {"full_name":"sample/demo-800","expected_repo_id":"800"}。手贴可省预期 ID。只核验 GitHub 公有仓库，返回 object_id、github_repo_id、full_name、verified_at。409 表示身份冲突，422 表示无法验证。解析不算认可。客户端随后以 object_id、expected_version=0、动作 UUID 提交已有 /endorsements，不传系统理由。
- 上游认证失败用 424 GITHUB_AUTH_REQUIRED，网络故障用 503 GITHUB_UNAVAILABLE。本机会话无效仍用 401。POST /imports/github 先提交任务并返回 202，用 run_id 查询或取消。重试保留原键，成功后用户发起新动作换键。
- GET /discover 与 MCP 共用有效过滤器、来源、数据不足状态。POST /discovery/peers 在实库拒绝未经独立核验的声明。未复核语料不参与结果。GET /feedback 返回本人标记。PUT /feedback/800 接受 {"kind":"known"}，kind 另可为 irrelevant、later。DELETE 同路径撤回。均只影响发现排序，非认可。
- GET /approvals 的 request_id 为 writer_id:operation:key，决定绑定当前 owner。旧 operation:key 仅在唯一时接受。GET /clients 供自检。导出仍走 POST /me/export，不含第三方语料、凭据和审批正文。

Phase E 补充。核验响应的 revoked_version 仅在本人有已撤回的直接认可时返回版本，恢复仍须乐观锁。GET /approvals 附最近 20 条 recent，限本人的请求号、客户端、操作和状态，无提交正文。
