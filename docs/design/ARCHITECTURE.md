# 架构 · 本地实现与商业目标

约束与替代方案见[决策日志](../decisions/DECISIONS.md)（D007、D020–D026 / ADR-01、ADR-03–ADR-08）。设计文档中文为主。

**风格（D020）：Modular Monolith（模块化单体），不是微服务。** 模块边界清晰、可独立测试；未来可按实测负载拆服务，初期只维护一套后端代码。

**语言（D021）：Python 后端 + TypeScript 前端。** 不因参考 Karakeep 而改为全 TypeScript。核心是协同过滤、图谱/相似度、推荐、信誉与趋势；Python 算法与数据生态适配度更高。TS 负责 Web 与类型化 API 客户端；MCP 用官方 Python SDK。详见 ADR-04。

**事件（D023）：当前状态 + 业务事件。** 同库事务写入；第一版无 Kafka、无完整 Event Sourcing。详见 ADR-05 与下文。

**引擎（D024）：** Profile / Graph / Discovery / Trust 自主组合；基础算法不重复发明；结果必须可解释且带版本与数据来源。

**MCP（D025）：** 按商业服务设计边界；现行 STDIO；云端 Streamable HTTP + OAuth 另批。

**成本（D026）：** 分层计算；MCP 优先读计算结果；禁止全量两两相似度。

## 目标架构 · Production V1.0

目标分层（首版只实现 GitHub Adapter 与必要核心；其余门户与服务逐步建设）：

```mermaid
flowchart TB
  subgraph clients [Clients]
    Web[Web App]
    Ext[Extension]
    Agent[AI Agent]
    ExtApp[External App]
  end

  GW[API Gateway / Caddy<br/>HTTPS · Rate Limit · Routing]

  subgraph iface [Interfaces]
    REST[REST API<br/>FastAPI / OpenAPI]
    MCP[MCP Server<br/>Streamable HTTP / STDIO]
  end

  Auth[Authentication / Authorization]
  Meter[Usage Metering]

  subgraph core [UniLike Core Engine · 平台无关领域层]
    Obj[Object Engine]
    End[Endorsement Engine]
    Prof[Profile Engine]
    Graph[Graph Engine]
    Disc[Discovery Engine]
    Trust[Trust Engine]
  end

  PG[(PostgreSQL<br/>核心价值数据资产)]
  Worker[Background Worker<br/>导入 · 计算 · 索引]

  subgraph adapters [Integration Adapters]
    GH[GitHub]
    Nostr[Nostr]
    X[X]
    Other[Others]
  end

  Web --> GW
  Ext --> GW
  Agent --> GW
  ExtApp --> GW
  GW --> REST
  GW --> MCP
  REST --> Auth
  MCP --> Auth
  Auth --> Meter
  Meter --> core
  core --> PG
  Worker --> core
  Worker --> PG
  adapters --> core
```

### 分层职责

| 层 | 职责 | 当前本地状态 |
| --- | --- | --- |
| Clients | Web、扩展、Agent、外部应用 | Web + MCP 客户端；扩展/外部 App 暂缓 |
| Gateway | HTTPS、限流、路由 | 本机回环直连 FastAPI；Caddy 待托管授权 |
| Interfaces | REST（OpenAPI）、MCP（STDIO / 未来 Streamable HTTP） | `unilike.api`、`unilike.mcp` 已有 |
| Auth / Metering | 主体解析、权限、用量（Open Core 计费前置） | Auth 已有；Metering 未建 |
| Core Engines | 平台无关业务能力（见下表） | 分包已成形；Trust 分散在 identity + 历史版本 |
| Store / Worker | 价值资产持久化；异步导入/计算/索引 | SQLite 同步导入；Worker / PostgreSQL 待授权 |
| Adapters | 外部源适配，向核心传过滤后 DTO | **仅 GitHub**；Nostr / X 禁止提前引入付费 API |

### Core Engines ↔ 代码包

领域存储与协议引擎（Object / Endorsement）加上**四个自主算法引擎**（D024）：

| Engine | 职责 | 基础砖块（开源/经典） | 自研组合 | 包 / 落点 |
| --- | --- | --- | --- | --- |
| Object | 通用对象识别与别名 | — | 稳定键、别名冲突策略 | `unilike.objects` |
| Endorsement | 多维认可、来源、撤回 | — | 来源矩阵、版本、同事务事件 | `unilike.endorsements` |
| **Profile** | 认可 → 兴趣向量 | TF-IDF、时间衰减、主题权重、稀疏矩阵 | 来源加权、维度 vs Star、`profile-v*` | `unilike.profile` |
| **Graph** | 人–人 / 人–物 / 物–物强度 | Jaccard、Cosine、共现、CF | 授权边界、支持去重、可解释边 | `unilike.graph` |
| **Discovery** | 未关注但高匹配对象 | 候选、排序、重排、个性化 | 过滤器、`data_scope`、不足拒答 | `unilike.discovery` |
| **Trust** | 评价者信誉与历史验证 | Bayesian、EigenTrust、时间验证（按需） | 与来源/审批对齐；无授权不伪造 | identity + history / approvals（待收拢） |

**可解释性最低要求：** 凡推荐/打分响应须含 `explanation`、`algorithm_version`、`data_scope`（或等价来源）、样本量/支持度；禁止只返回「95 分」而无依据。样本不足时 `status`/`unavailable` 明示。

依赖方向：**Adapters → Core；Interfaces → Auth → Core → Store。** 禁止 REST/MCP 绕过领域规则直写库或直调外部 API（导入任务经 GitHub Adapter + Core）。

## 本地 P1/P2 运行图（现行）

Windows 单机、单数据目录；两个 Python 入口加载同一应用包。

```mermaid
flowchart TD
  W[Next.js Web] -->|同源代理| R[FastAPI]
  A[用户选择的 MCP 客户端] -->|STDIO| M[官方 Python SDK]
  R --> S[共享用例与权限策略]
  M --> S
  R --> I[本人 Star 导入任务]
  I -->|只读 HTTPS| G[GitHub REST]
  I --> S
  S --> O[对象解析]
  S --> E[关系与事件]
  S --> P[检索与画像]
  S --> Disc[发现 / 协同过滤]
  O --> D[(SQLite)]
  E --> D
  P --> D
  Disc --> D
```

## 依赖方向和运行

- `apps/api` 与 `apps/mcp`（实现于 `unilike.api` / `unilike.mcp`）只负责传输、上下文建立、校验和错误映射。`identity` 验证 owner、actor、writer、权限与确认，先限定可读集合再做计数、连接、排序和翻页。适配器向核心传入已过滤 DTO。
- `database/migrations` 由单独命令执行，两个入口核对版本和同一个绝对路径。SQLAlchemy 每次请求一个会话；本地 SQLite 每连接启用外键、busy_timeout，初始化 WAL，写事务短小。写锁等待超限返回 `BUSY`。禁止事务跨网络或人工确认。
- FastAPI 仅一个本地进程负责导入与 Web 会话。重启标记遗留运行批次 interrupted。MCP 可独立读库，确认写入需要 Web。Pytest、Playwright 分别验证领域、接口和实际交互。
- 模块测试：优先对 `objects` / `endorsements` / `profile` / `graph` / `discovery` 做无传输层单测；接口层测鉴权与映射，不重复领域断言。

## 身份和数据流

1. 初次启动生成本地 owner，运行目录限当前 OS 用户。Web 和 API 仅绑定 `127.0.0.1`。后端一次性随机配对码在本机终端交付，经同源 POST 换短期 HttpOnly、SameSite=Strict 会话。校验 Host、Origin 和写请求 CSRF。
2. 本地用户为每个 STDIO 客户端配置可撤销随机凭证。默认只读；写操作经本地授权队列确认。禁止靠模型声称「用户已确认」授权。
3. 日志只留请求 ID、状态码、计数、耗时，屏蔽 URL、查询词、理由、密钥与协议正文。
4. GitHub 凭据仅注入后端导入 / Search 环境。普通 URL 不发起网络请求。共享、远程 MCP、多用户和云同步均需单列设计（租户、限流、密钥、恢复演练）。

## GitHub 导入状态机

- 经用户授权，用 `GET /user` 绑定稳定用户 ID。仅处理本人公开仓库。`GET /user/starred` 分页导入；限制页数、总请求、超时；拒绝跨域重定向。
- 一次一个本人批次。每页事务 upsert。`queued → running → succeeded | partial | failed | cancelled | interrupted`。只有 succeeded 可结算确定的缺失 Star 撤回。
- 401/无权限失败；429 按 Retry-After 等待。中断或部分失败整批不做缺失撤回。绝不修改 GitHub 或触及主动认可。

## Event-Driven 路径（状态 + 事件，非 Kafka）

普通 Like 表「插入即赞、删除即取消」无法支撑历史价值研究。UniLike 在**同一数据库事务**内维护：

```mermaid
flowchart TD
  U[用户 / AI 执行认可]
  S[Endorsement Service<br/>同一数据库事务]
  CS[Current State<br/>当前有效认可]
  EL[Event Log<br/>认可变化历史]
  W[Background Worker<br/>后续引入]
  P[更新兴趣画像]
  G[更新关系图谱]
  D[更新发现信号]

  U --> S
  S --> CS
  S --> EL
  CS --> W
  EL --> W
  W --> P
  W --> G
  W --> D
```

| 层 | 现行 | 目标 |
| --- | --- | --- |
| Current State | `endorsements` + values | 不变；查询默认读状态 |
| Event Log | `endorsement_history`（create/update/revoke/restore） | 扩展为领域事件目录；可选通用 `domain_events` |
| Worker | 无；画像/图谱/发现同步计算 | 持久化任务队列 + Worker 异步刷新派生数据 |
| 传输 | 进程内 | PostgreSQL 事务事件 / outbox；**禁止**无授权上 Kafka |

**领域事件名（契约，逐步发射）：** ObjectRegistered、ObjectMerged、EndorsementCreated、EndorsementUpdated、EndorsementRevoked、GithubStarsImported、EvidenceSubmitted、SharingConsentChanged、ProfileRecalculated、ValueSignalGenerated。

新写路径（认可、导入结算、同伴同意）必须同时留下可追溯事件或明确记录「为何无事件」。读路径：产品 UI/MCP 默认看 Current State；分析与发现者研究读 Event Log（权限内）。

**删除与匿名化：** 用户清空/删记录时，事件中的个人字段须删除或去标识；保留策略到期可purge。不得以「事件不可变 / 审计」拒绝合法删除。

## 演进规则（Modular Monolith → 可拆服务）

| 阶段 | 存算 | 允许做 | 禁止做 |
| --- | --- | --- | --- |
| 本地开源核（现行） | 单进程 + SQLite | 按 Engine 分包、独立测试、GitHub Adapter、Discover CF、状态+历史同事务 | 微服务拆分、Kafka、付费 X API、提前图数据库 |
| 托管预备 | 同构包 + PostgreSQL 方言迁移 | Gateway、Metering、后台 Worker、任务/outbox 表、Streamable HTTP MCP | 无负载证据的服务拆分；完整 ES 框架 |
| 按需拆分 | 热点 Engine 独立进程 | 仅拆有实测瓶颈的模块，保留共享契约与事件名 | 为「看起来像云原生」而拆 |

## 分层计算与成本（D026）

| 场景 | 策略 |
| --- | --- |
| 用户点赞 / 认可 | 实时写状态 + 事件 |
| 个人兴趣画像 | 增量 / 失效后重算 |
| GitHub Star 同步 | 用户触发或低频；稳定 repo id、分页、限流、ETag 条件请求（304） |
| 用户 / 对象相似度 | 异步批量；共同对象索引、稀疏矩阵、Top-K；**禁止**全用户两两 |
| 个性化推荐 | 候选预计算 + 实时轻量排序 |
| 群体趋势 | 定时聚合 |
| MCP 查询 | 优先读已计算结果 |
| AI 内容理解 | 费用与配额由调用方承担 |

P1/P2 直接用 SQL 与内存集合运算；协同过滤在 `graph` + `discovery` 内完成，**不调用大模型**。按撤回时效、并发写冲突与实测查询延迟决定是否引入 PostgreSQL。暂缓向量库、Neo4j、Redis、GPU、微服务、Kafka 和集群，直至有证据与单独授权。
