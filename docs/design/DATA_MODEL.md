# 数据字典与完整性

约束见 [DECISIONS](../decisions/DECISIONS.md) D007 / D022 / D023。默认本地 SQLite；云端目标 PostgreSQL（另批）。ID 为不透明 UUID 文本，外部 ID 存字符串。时间一律 UTC。下表 `?` 可空；JSON 仅白名单结构。

**原则（D022）：** 先明确概念边界与目标表目录，**不要求一天建全表**；新增表须映射到概念模型，禁止平行双写。派生结果可先计算后物化。

**原则（D023）：** **Current State + Event Log**。写操作在同一事务更新状态并追加事件；禁止「取消认可只删行、不留史」。第一版无 Kafka / 完整 Event Sourcing。事件支持保留、匿名化与用户删除——隐私优先于「不可变」。

## 概念模型（非完整物理 ER）

```mermaid
flowchart TB
  Identity[Identity<br/>用户 / 组织 / Agent]
  Object[Object<br/>万物统一标识]
  Endorsement[Endorsement<br/>核心价值认可关系]
  Dimension[Dimension<br/>价值认可维度]
  Evidence[Evidence<br/>证据与验证]
  VC[Value Computation]
  Profile[User Profile<br/>兴趣特征]
  Relations[Object Relations<br/>对象关系与相似度]

  Identity --> Endorsement
  Object --> Endorsement
  Endorsement --> Dimension
  Endorsement --> Evidence
  Identity --> Profile
  Object --> Relations
  Endorsement --> VC
  Dimension --> VC
  Evidence --> VC
  VC --> Profile
  VC --> Relations
```

## 目标表目录 · 查漏补缺

| 目标表 | 职责 | 现行落点 | 阶段 |
| --- | --- | --- | --- |
| users | 用户账户（登录/计费主体） | 未独立；本地 `identities` type=local 兼任 owner | P3+ 云账户时拆出；本地暂不改名 |
| identities | 人类、Agent、外部身份 | **已有** `identities` | 现行 |
| workspaces | 个人 / 团队 / 企业空间 | 未有；以 `owner_id` 单人空间近似 | P2-02+ 多租户；引入前禁止假设跨 owner 共享 |
| objects | 万物统一标识 | **已有** `objects`（metadata JSON 内嵌） | 现行 |
| object_aliases | 跨平台对象映射 | **已有** `object_aliases` | 现行 |
| object_metadata | 对象扩展信息 | 落在 `objects.metadata` JSON | 字段膨胀或需索引时再拆表；避免双源 |
| endorsements | 核心认可关系 | **已有** `endorsements` | 现行 |
| endorsement_values | 多维认可值 | **已有** `endorsement_values` | 现行 |
| endorsement_events | 认可 / 变更 / 撤回事件 | **已有** `endorsement_history`（概念名 events ≡ history） | 现行保留物理名；文档用 events 亦可 |
| dimensions | 标准评价维度 | **已有** `dimensions` | 现行 |
| evidence | 评价依据与结果验证 | 部分：`endorsements.reason`；无独立表 | P2+：结构化证据（链接、校验状态）再建模；禁止伪造群体证据 |
| user_profiles | 用户兴趣特征 | **计算型** `profile-v1`（不落库） | 需缓存/跨会话趋势时再物化 `user_profiles` |
| object_relations | 对象间计算关系 | **计算型** `graph` / CF 结果（不落库） | 大规模或复用排序时再物化；含相似度与共现 |
| object_snapshots | 项目历史状态快照 | 仅 `objects.observed_at` + 当前 metadata | Discover/趋势需「当时热度」时再建 |
| integrations | 第三方平台连接配置 | 部分：`identities` GitHub 绑定 + 环境 Token | P2+ 多平台；**禁止**库内明文 Token |
| sync_jobs | 导入及同步任务 | **已有** `import_runs`（概念名 sync_jobs） | 现行保留物理名；泛化 provider 时扩展列 |
| consent_records | 数据共享授权 | 窄实现：`discovery_peers`（同伴语料同意） | P2-02 通用同意账本；peers 可迁为 consent 子类 |
| api_usage | API / MCP 调用计量 | 未有 | 对应架构 Metering；P3 / Open Core 云端 |
| subscriptions | 商业订阅 | 未有 | P3+；另批支付授权 |
| audit_logs | 安全与关键操作审计 | 部分：`endorsement_history`、`write_requests`、导入 counts | P3 托管前补全（登录、导出、同意变更） |

### 现行另有、目标目录未点名（保留）

| 表 | 职责 | 说明 |
| --- | --- | --- |
| credentials | Web / MCP 凭证摘要 | 继续独立；勿并入 users |
| write_requests | Agent 写入审批队列 | Trust / 授权路径 |
| request_key_tombstones | 删除后防重放 | 安全必需 |
| app_meta | 库级元数据 | 本地配对等 |
| discovery_peers / discovery_peer_objects | 授权同伴语料 | 协同过滤专用；未来可挂 consent_records |

## 现行物理表（已实现）

| 表 | 字段与约束 |
| --- | --- |
| identities | id PK, owner_id FK→identities, type(local/github/agent), provider, provider_subject, created_at。local 自指，UNIQUE(provider,provider_subject)，每 owner 最多一个 GitHub 绑定 |
| credentials | id PK, owner_id, writer_id, kind(web/mcp), secret_hash UNIQUE, scopes, expires_at, revoked_at?。限 owner 内引用 |
| objects | id PK, canonical_key UNIQUE, type(repository/url), source, external_id?, url, title?, metadata JSON, observed_at?, created_at。UNIQUE(source,external_id) 对非空 ID 生效 |
| object_aliases | id PK, object_id FK, alias_key, source, valid_from, valid_until?。同一 alias_key 同时只允许一个当前映射，历史冲突禁止自动合并 |
| import_runs | id PK, owner_id, actor_id, provider, scope, status, page, counts JSON, error_code?, retry_at?, started_at, finished_at?。按 owner/provider 对 queued 或 running 建部分唯一索引 |
| endorsements | id PK, owner_id, actor_id, writer_id, object_id FK, source_type, source_event_id?, reason?, visibility=private, status(active/revoked), occurred_at?, imported_at?, last_seen_run_id? FK, created_at, updated_at, version。UNIQUE(owner_id,object_id,source_type) |
| dimensions | key PK, label, description。初始六项见 [PRD](../requirements/PRD.md) |
| endorsement_values | endorsement_id FK, dimension_key FK，联合主键。只记明确选择 |
| endorsement_history | id PK, endorsement_id FK, version, action, writer_id, occurred_at, changed_fields。每版本一条，仅存变更字段名及动作，避免复制旧理由 |
| write_requests | owner_id, writer_id, operation, key, payload_hash, target_id?, expected_version?, pending_payload?, state, expires_at, result_id?, result_version?。主键(owner_id,writer_id,operation,key)，哈希覆盖规范化后的整个请求与目标 |
| discovery_peers | id PK, owner_id, peer_key, display_label, consent_note, created_at, expires_at?, revoked_at?。UNIQUE(owner_id,peer_key)。仅存**本人确认同意**的同伴语料元数据，不作公开用户目录 |
| discovery_peer_objects | id PK, peer_id FK→discovery_peers, github_repo_id, full_name?, html_url?, created_at。UNIQUE(peer_id,github_repo_id)。同伴 Star/关注对象快照，供 Jaccard/Cosine 协同推荐 |

owner、actor 和 writer 引用 identities，使用复合 FK (owner_id,id) 保证同属。对象经本人关系访问，禁止通过对象 ID 枚举孤立对象。索引覆盖(owner_id,status,updated_at,id)、(owner_id,source_type,occurred_at)、(dimension_key,endorsement_id)、last_seen_run_id、discovery_peers(owner_id)、discovery_peer_objects(peer_id)。P1 仅单 owner。协同过滤只用授权同伴与本人已知集，不调用大模型，不合成陌生人背书。

### 领域事件目录与现行映射（D023）

| 事件名 | 含义 | 现行 |
| --- | --- | --- |
| ObjectRegistered | 新对象入库 | 对象 upsert 无独立事件行；后续可记 |
| ObjectMerged | 别名冲突后的显式合并 | P1 禁止自动合并；事件预留 |
| EndorsementCreated | 新建有效认可 | `endorsement_history.action=create` |
| EndorsementUpdated | 维度/理由等变更 | `action=update` |
| EndorsementRevoked | 撤回（含恢复前的 revoke） | `action=revoke`；restore 为恢复 |
| GithubStarsImported | Star 导入批次结果 | `import_runs` 终态；可增细粒度事件 |
| EvidenceSubmitted | 结构化证据提交 | 表未建 |
| SharingConsentChanged | 共享/同伴同意变更 | `discovery_peers` 创建/撤销；通用 consent 后归并 |
| ProfileRecalculated | 画像物化完成 | 现行同步计算，无事件 |
| ValueSignalGenerated | 发现信号写出 | 未建；Worker 阶段 |

通用 `domain_events(id, owner_id, type, payload, occurred_at, …)` 与 `jobs` 队列表：有 Background Worker 时再引入；引入前禁止第二套认可历史。

### 事件保留与删除

- 默认：事件追加，供时间线与发现者研究（本人或授权范围）。  
- 撤回：状态为 revoked，事件保留 revoke 记录（不是静默删史）。  
- 用户删除单条 / 清空库：级联删除或去标识相关事件中的个人字段（理由、可识别 URL 等）；不得残留可再识别内容。  
- 保留期限与匿名化规则在上云 / 多用户前单列；本地 P1 以「清空即物理删库」为准。

### 近期补缺优先级（有迁移时才做）

1. **evidence（结构化）** — 当 reason 不足以支撑 Trust / 验证展示时拆表；外键 endorsement_id。  
2. **consent_records** — P2-02 通用授权；迁移时评估是否吸收 discovery_peers。  
3. **object_snapshots / object_relations / user_profiles** — 仅在计算成本或趋势产品要求物化时添加；先写算法版本与失效策略。  
4. **domain_events + jobs（可选）** — Worker 异步刷新画像/图谱/发现信号时引入；与 endorsement_history 分工写清。  
5. **workspaces** — 团队空间前必须先有主体模型；在此之前继续 `owner_id`。  
6. **api_usage / subscriptions / audit_logs / users** — 托管与收款授权后，与 Metering 一并设计。

## 来源矩阵

| 来源 | owner / 行为主体 actor / 实际写入 writer | 维度与写权限 | 统计 |
| --- | --- | --- | --- |
| native_star | local / 本人 GitHub / 导入服务身份 | 空集合，理由 null。仅同步器可更新 | 兴趣，单列 |
| human_direct | local / local / 配对 Web 用户 | 1–6 项，Web 主动操作 | 真人主动 |
| user_directed_agent | local / local / 已配对 agent | 1–6 项，服务端核验逐笔授权 | 单列委托 |
| ai_independent | 未来独立 Agent | P1 拒绝创建 | 排除真人及默认画像 |

导入服务使用专用 type=agent、provider=internal 的不可登录身份。外部 writer 无权使用该身份。Web 用户可管理本人的主动与受托记录，修改理由只允许原来源入口。Agent 仅能变更自己写入的受托记录，其他 Agent 不能覆盖。原生记录可从本地删除。维度数和身份组合在用例事务中校验，数据库 CHECK 限制枚举、可见性和原生理由。

## 对象、时间和更新

- 仓库 `github:repository:<id>`。保存 full_name、html_url、可用 description/topics/language/license/stargazers_count 与观察时间。重命名保留旧别名。旧名被其他 ID 重用时关闭旧映射，要求用已确认 object_id 选择，禁止迁移旧关系。仓库 URL 只解析已导入、无歧义的映射，未知仓库提示先导入。普通路径如 issue 保持独立 URL。
- 网页 `web:<normalized_url>`。保留原 URL，规范化 scheme、主机和默认端口。保留路径大小写、尾斜杠、片段、查询顺序与重复键，P1 不删参数。标准 GitHub 仓库根链接统一走仓库规则，避免双建。
- `occurred_at` 是原生 starred_at 或首次主动认可时间，来源缺失时 null。`imported_at` 为本次原生关系首次入库时间，重复观察只改 last_seen_run_id。新一轮 Star 重设行为与导入时间。`observed_at` 是元数据快照时间，当前热度不能还原过去。`created_at` 为首次建行，`updated_at` 为业务变化时间。历史的 occurred_at 为本地事件时间。
- 首次创建版本 1。更新全量替换维度和理由，版本符合才提交。相同内容无变化时不追加历史。撤回改变状态，恢复需新请求和当前版本，复活时重置认可时间。重复撤回无副作用。关系、值、历史和请求结果同事务提交。并发唯一冲突重读后比较版本。
- 请求先查幂等，再查版本。相同键和负载复用原结果 ID 与版本，返回当前授权状态。异参同键冲突。已失效的授权拒绝重放。每次新动作使用随机 UUID 请求键。结果仅保留最小定位信息。记录删除后仅保留本地密钥生成的请求键 HMAC，阻止旧键再次写入，不含目标和内容。清空时一并删除并轮换身份与凭证。

## 画像算法 profile-v1

先按 owner、active、来源、UTC 半开时间窗筛关系。未传窗口包括未知时间，传任一端点则排除未知。按 object_id 去重，只统计 repository。每仓库每小写主题计一次、主语言至多一次，缺失计数单列。按计数降序再按键升序。月份取命中关系中最新有效行为月，全部缺失计 unknown。返回样本总数、标签覆盖、每项最多三个按 ID 排序的证据对象。撤回一个来源后若仍有有效来源，仓库保留。

固定样本仅用于测试。仓库 A 有 Star 与真人认可，主题 MCP、agent，Python。B 只有 Star，主题 mcp，语言未知。另有普通 URL。结果仓库 2，mcp 2、agent 1，Python 1，缺语言 1。撤回 A 的真人认可后总数仍为 2，按真人筛选则为 0。

## 数据生命周期

撤回即时移出默认查询、画像和后续计算，本人可按 ID 或状态复查；**撤回写入事件，不靠删状态行抹去历史**（D023）。导出一致性快照包括本人有效和已撤回关系、对象、别名、维度、历史、来源和导入摘要，排除凭证、授权队列和他人数据。删除记录级联清理历史和值、待批负载、无引用对象与别名，删除相关请求内容并处理上述防重放摘要；若存在 `domain_events`，同步清除或匿名化。删除与导入互斥，运行中返回 BUSY。清空需本人再次确认，停止写入、失效所有会话、关闭连接、删除本地库及 WAL/SHM、重新配对。P1 无自动备份，用户另存的导出及已交给客户端的副本由持有人管理。逻辑删除无法保证磁盘物理擦除。P2 上云前须确定备份到期、事件保留/匿名化与恢复后重放删除清单的规则——**事件不可变不得对抗删除权**。

## Phase E · 私有反馈

discovery_feedback 以 owner_id 和 github_repo_id 作复合主键，记录 kind 与 updated_at。独立于认可关系和画像，保留至撤回或清库，纳入本人导出。已有同伴表保留待核查，当前版本不开放实库共享，授权模拟仅存在隔离测试 session。回退 0004 会丢弃新反馈，须先导出并在副本演练。
