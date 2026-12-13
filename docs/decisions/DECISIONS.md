# 决策日志

2026-12-12 · 继承创始纪要 §16。Founder 负责决策，ChatGPT 参与评审。修改时追加日期、决策人、依据、受影响任务及替代关系。当前请求明确本轮止于 Phase 0。

| ID | 决策内容 | 状态 |
| --- | --- | --- |
| D001 | Bookmark Everything → Endorse Everything | 已认同 |
| D002 | 无平台付费模型依赖，无高额数据采购、X API 或全网采集 | 已认同、执行约束 |
| D003 | Codex 核心与接口，Cursor 前端与联调 | 已认同 |
| D004 | MCP First，外部真实关系可追溯 | 建议基线 |
| D005 | GitHub 首发，普通 URL 手输 | 建议基线 |
| D006 | P1 个人闭环，P2 验证授权发现 | 建议基线 |
| D007 | Python + SQLite + Next.js，本地优先 | 建议，见 ADR-01；理由见 D021 / ADR-04 |
| D008 | 默认私有、主体隔离、来源可辨、可撤回导出删除 | 必须满足的安全要求，具体机制待审 |
| D009 | 独立实现，借鉴 Karakeep 交互 | 本轮遵循的基线 |
| D010 | 基础开源与商业服务 | 假设，范围和许可待定 |
| D011 | 7 个开发日、90 日验证、小规模云上限每月 30 美元 | 建议目标，未承诺、未授权支出 |
| D012 | 早期信号、信誉、推广和 Marketplace | 暂缓 |
| D013 | Founder 与 ChatGPT 先评审 Genesis，Founder 放行后进入 P1 | 本次请求 |
| D014 | 首期本人公开仓库 Star，缺失逐项确认，Agent 逐笔授权 | 建议，见 ADR-02 |
| D015 | 本次后续指示由 Cursor 接手全栈交付，Codex 提供骨架、WBS、交接指令与可选评审。常规双工具模式按 D003 | Founder 本次明确指示 |
| D016 | DOC 采用 docs 下的 intent、requirements、design、decisions、delivery、evidence 六区，根目录保留入口与索引 | 参考既有 OnePage 项目的可逆目录选择 |
| D017 | Founder 直接确认“批准 G0，仅授权 Cursor 进行本地 Phase 1 开发”。D013 的放行条件已满足。Cursor 从 P1-01.01 执行至 G1 验收，完成后提交评审。 | 2026-12-12 已批准，取代此前 G0 待办状态 |
| D018 | 商业方向：Open Core；三大收入支柱为开发者订阅、企业技术情报、AI Agent 数据服务。产品假设含 Pro / Radar / Promotion / MCP Cloud / Intelligence / Marketplace。不把开源核心立刻付费墙化；发现与推广分离；禁止出售个人信息。工程仍按 P1→P2→P3 证据推进，付费与托管另批。文案见 docs/intent/COMMERCIAL.md。 | 2026-12-13 Founder 明确方向；定价为假设 |
| D019 | Founder 确认 **G1 通过**，并 **放行 P2**。因产品验收反馈「仅标签提取无业务价值」，授权 Cursor 立即交付 **个人 Discover**：排除本人已知 Star/认可；用画像主题对候选做可解释匹配；`data_scope=personal_match`；**禁止**冒充群体背书。候选仅来自本人 Token 的限流 GitHub Search（非全网抓取）。多用户授权共享与群体证据仍按 P2-02 / G1a。P2-01.01 试用材料可并行起草；真实招募仍属 Founder。 | 2026-12-13 已批准 |
| D020 | 商业级目标架构采用 **Modular Monolith（模块化单体）**，不采用微服务。模块边界清晰、可独立测试；未来可按负载拆服务，初期只维护一套后端。目标分层见 [ARCHITECTURE](../design/ARCHITECTURE.md)（Gateway → REST/MCP → Auth/Metering → Core Engines → Store/Worker → Adapters）。首版只实现 **GitHub Adapter** 与必要核心；Nostr / X / 扩展入口、Caddy、PostgreSQL、独立 Worker 逐步建设，**另批授权**。与 D007（本地 SQLite）并存：本地开源核仍可单进程 SQLite；云端目标存 PostgreSQL。 | 2026-12-13 Founder 明确建议 |
| D021 | **坚持 Python 后端 + TypeScript 前端**，不改为全 TypeScript。Karakeep 可参考交互与 MCP 形态，**不强制同栈**。核心业务是协同过滤、图谱/相似度、推荐、信誉与趋势，非传统 CRUD；Python 在数据与推荐生态上适配度更高。Go 高并发优势非当前瓶颈。栈同时服务 AI FDE 实践（Python 后端、TS 前端、MCP）。见 ADR-04。 | 2026-12-13 Founder 明确建议；强化 D007 |
| D022 | 采纳商业级**概念数据模型**边界（Identity–Object–Endorsement–Dimension–Evidence → Value Computation → Profile / Object Relations），并锁定目标表目录（users…audit_logs）。**不要求一次建全表**；现行表查漏补缺、命名映射与分阶段落地见 [DATA_MODEL](../design/DATA_MODEL.md)。禁止无映射的平行表导致双写；派生表（profiles、relations、snapshots）仅在有缓存/审计需求时物化。 | 2026-12-13 Founder 明确建议 |
| D023 | **从第一天采用 Event-Driven 思想**：当前状态表 + 业务事件表（非「点赞一行删一行」）。领域事件目录见 ADR-05 / [ARCHITECTURE](../design/ARCHITECTURE.md)。第一版**不要** Kafka，也**不要**完整 Event Sourcing；用同库事务写状态与事件，后续 PostgreSQL 事件表 + 持久化任务队列 + Worker 即可。历史须支持保留期限、匿名化与删除——**不得**以「事件不可变」拒绝用户删除个人数据的请求。 | 2026-12-13 Founder 明确建议 |
| D024 | **四个算法引擎自主掌控**：Profile、Graph、Discovery、Trust。基础设施用开源；成熟基础算法（Jaccard/Cosine 等）不重复发明，自研重点是**组合方式**使真实认可产生可解释的价值发现。所有推荐须含**可解释性、algorithm_version、data_scope/来源与样本充分性**——禁止只返回裸分数。见 ADR-06。 | 2026-12-13 Founder 明确建议 |
| D025 | **MCP 按商业服务设计**：本地开源版 STDIO + 本地用户；云端目标 Streamable HTTP + 标准 **OAuth**（按所选 MCP 协议版本做资源元数据与 Token 校验，不自造认证协议）。细粒度 scope：`objects:read`、`endorsements:read|write`、`profile:read`、`discovery:read`、`graph:read`、`analytics:read`。读权限**不蕴含**写赞/撤回/公开分享。Agent 可独立权限、额度与授权生命周期。见 ADR-07 / [MCP_SPEC](../design/MCP_SPEC.md)。云端 MCP **另批授权**。 | 2026-12-13 Founder 明确建议 |
| D026 | **从第一天控制运营成本**：分层计算（点赞实时写；画像增量；相似度异步/稀疏 Top-K；推荐=候选预计算+实时排序；趋势定时；MCP 优先读计算结果；AI 内容理解费用由调用方承担）。禁止全用户两两相似度。GitHub Importer：稳定对象 ID、分页、限流、条件请求（ETag→304 省额度）；Star 时间戳可用。见 ADR-08。 | 2026-12-13 Founder 明确建议 |
| D027 | 项目、产品、本地工程及 GitHub 仓库统一为 **YesCue**，口号 **Every Yes Is a Signal.**。包名、CLI、MCP 工具及配置使用 yescue / YESCUE。创始纪要只做同名替换，原件可从 d045368 取回。历史截图按拍摄时保留。VNext 功能、推送、发布、支出仍需分别批准。 | 2026-12-13 Founder 明确指定 |
| D028 | Founder 批准 Codex 负责 Phase E 独立分支 V00–V08 本地实现、测试和验收。基线 bf935e0。保持默认私有、成本及审批边界，完成后提交 Founder 评审。未授权推送、合并、部署、付费或对外试点。 | 2026-12-13 已批准 |
| D029 | Founder 批准将 Phase E 合入 `main`，并领取 **V09**。范围：真实 GitHub 两轮导入、真实 MCP 读/批准/拒绝/撤销、五名初次用户独立操作及计时（A01、A08、A11）。仍禁止部署、付费、对外公开试点和静默招募。五名参与者由 Founder 提供，Cursor 只准备协议与记录。 | 2026-12-13 已批准 |

D017 仅覆盖在本地实现、测试、记录和验收 Phase 1。D019 关闭 G1 门并授权 P2；个人 Discover 可先于多用户试点落地。公开发布、远程推送、部署、付费及许可证选择仍另行决定。D018 更新产品与商业叙事，不授权立即实现收款或云端。D020 锁定架构风格，不授权立刻上云或拆服务。D021 锁定语言分工，禁止无证据的全栈 TS 重写。D022 锁定概念模型与目标表目录，不授权立刻迁移商业表或破坏性改名。D023 锁定事件思想与隐私删除优先，不授权引入消息中间件。D024–D026 锁定引擎/MCP 商业边界/成本策略，不授权立刻实现远程 OAuth、计费或全量预计算基础设施。

## ADR-01 · 本地运行边界

提案 · 2026-12-12 · Founder 决策。小团队需要 Windows 上两种入口共享权限规则，无法提前预估多用户吞吐。

| 方案 | 成本与复杂度 | 扩展与约束 |
| --- | --- | --- |
| 同一 Python 包，API 和 STDIO 各自加载，共用本地 SQLite | 无额外服务，迁移与连接配置要统一 | 读取可独立运行，写入串行、数据库只供可信本机 |
| MCP 调用常驻 HTTP，单一写入进程 | 需处理服务启动、网络认证与错误转换 | 集中控制方便，多机扩展前仍需服务端鉴权 |

建议第一种。团队熟悉度待首轮安装验证。P1-01/02 统一路径和迁移，P1-07 压测双入口并发。出现持续锁冲突或需要远程访问时重评服务化和 PostgreSQL。

## ADR-02 · 最小权限及确认

提案 · 2026-12-12 · Founder 决策。真实 Star 和 Agent 代写都可能被误归属。建议用本人只读凭据校验稳定 ID，仅导入公开仓库。用户名免认证更易上手，但无法单凭用户名证明归属。缺失 Star 的逐项复核会增加请求，超出预算就保留待核状态。P1-03 实测请求量与权限。

Agent 长期写许可减少操作，难以把具体理由追溯到本次指令。建议先展示完整拟变更，用户在本地 Web 一次确认后按相同请求重试。P1-05 检查重放和拒绝，P1-06 观察确认摩擦。两者都依赖可信本地环境。

## ADR-03 · Modular Monolith（非微服务）

提案 · 2026-12-13 · Founder 建议（D020）。小团队需边界清晰与可测性，但初期不应承担服务网格、多库一致性与跨服务运维成本。

| 方案 | 成本与复杂度 | 扩展与约束 |
| --- | --- | --- |
| Modular Monolith：一套后端进程/包，按 Engine 分包与依赖方向 | 低运维；模块间可进程内调用；单套迁移 | 模块边界靠包与测试守住；热点模块可日后拆出独立服务 |
| 微服务：按引擎拆部署与 API | 鉴权、观测、事务与发布链路成倍增加 | 过早优化；与当前本地优先、单人团队冲突 |

建议 Modular Monolith。依赖只允许：Adapters → Core Engines；Interfaces（REST/MCP）→ Auth → Engines → Store。禁止 Interfaces 直连 Adapter 绕过领域规则。拆分触发条件：单模块持续成为吞吐瓶颈、需独立扩缩或独立发布节奏，且有实测负载证据。

## ADR-04 · Python 后端（非全 TypeScript）

提案 · 2026-12-13 · Founder 建议（D021）。Karakeep 值得参考，但不等于必须同技术栈。

| 评估维度 | Python + TypeScript | 全 TypeScript | Go + TypeScript |
| --- | --- | --- | --- |
| SaaS 开发效率 | 高 | 高 | 中高 |
| 数据分析 | 极强 | 中等 | 中等 |
| 推荐算法生态 | 极强 | 中等 | 中等 |
| AI / MCP 生态 | 强 | 强 | 可用 |
| 高并发服务 | 强 | 强 | 极强 |
| 初期维护难度 | 中 | 低 | 中 |
| YesCue 算法研发适配度 | 极高 | 高 | 中高 |

核心业务不是传统 CRUD，而是 Collaborative Filtering、Graph / Similarity Computing、Recommendation、Reputation、Trend Analysis。Python 在这些领域的数学与科学计算生态更成熟；标准库即可起步（当前 Jaccard/Cosine），NumPy / SciPy / NetworkX 按需引入，禁止无证据上重型 ML 栈或付费推理。

分工：**Python** = Modular Monolith 后端（FastAPI + MCP SDK + Engines）；**TypeScript** = Next.js Web 与类型化客户端。全 TS 可降低一语言成本，但会削弱算法与数据分析路径，且触发无业务收益的重写。Go 的极强并发非 P1/P2 瓶颈。重评触发：算法长期卡在生态缺口，或单一语言团队成本压倒适配度——须另记决策。

## ADR-05 · 状态表 + 业务事件（非 Kafka ES）

提案 · 2026-12-13 · Founder 建议（D023）。普通点赞产品可「插入/删除一行」；YesCue 要研究**历史价值关系**（何时认可、是否撤回、方向何时受关注、谁具备早期发现能力），因此读写路径必须区分**当前有效状态**与**变化事件**。

```text
用户/AI 执行认可
        ↓
 Endorsement Service  （同一数据库事务）
     ↙              ↘
Current State     Event Log
当前有效认可       认可变化历史
     ↘              ↙
   Background Worker（后续）
     → 更新兴趣画像 / 关系图谱 / 发现信号
```

| 方案 | 取舍 |
| --- | --- |
| 仅状态表（删行即无史） | 实现简单；无法做时间线、趋势、发现者研究 |
| 完整 Event Sourcing + Kafka | 可重放；运维与框架成本过高，不适初期 |
| **同库事务：状态 + 事件；可选 outbox/任务表 + Worker** | 保留历史分析能力；与 Modular Monolith 一致 |

**领域事件目录（契约名，逐步落库）：** ObjectRegistered、ObjectMerged、EndorsementCreated、EndorsementUpdated、EndorsementRevoked、GithubStarsImported、EvidenceSubmitted、SharingConsentChanged、ProfileRecalculated、ValueSignalGenerated。

**现行映射：** `endorsements` = Current State；`endorsement_history`（create/update/revoke/restore）= 认可类 Event Log；`import_runs` 覆盖导入批次（GithubStarsImported 的粗粒度前身）。通用 `domain_events` / 任务队列表尚未建——有 Worker 需求时再加，避免双写。

**隐私优先于「不可变」：** 事件表默认追加，但必须支持按保留策略过期、字段匿名化、以及用户清空/删除时的级联清除或去标识。禁止以审计/ES 为理由永久保留已要求删除的个人内容（理由原文、可识别 URL 等）。聚合研究仅用脱敏或授权范围数据。

## ADR-06 · 四引擎与可解释推荐

提案 · 2026-12-13 · Founder 建议（D024）。其他基础设施尽量开源；下列引擎由 YesCue 控制组合逻辑。

| Engine | 职责 | 可用基础算法（不重复发明） | 自研重点 |
| --- | --- | --- | --- |
| Profile | 真实认可 → 可计算兴趣向量 | TF-IDF、时间衰减、主题权重、稀疏表示 | 来源加权、维度与 native_star 区分、版本化画像 |
| Graph | 人–人、人–物、物–物关联强度 | Jaccard、Cosine、共现、协同过滤 | 授权同伴边界、支持人数去重、解释边 |
| Discovery | 未关注但高匹配的对象 | 候选生成、排序、重排、个性化 | 过滤器组合、data_scope、不足样本拒答 |
| Trust | 评价者信誉 | Bayesian、EigenTrust、时间验证等（按需） | 与来源矩阵对齐；无授权不伪造声誉 |

**响应契约最低字段：** `score`（若有）、`explanation`、`algorithm_version`、`data_scope`、有效样本量或 `support_*`、以及不足时的 `status`/`unavailable`（例如样本不足不得装作 95 分共识）。MCP/REST 发现与画像均遵守；禁止只返回裸分。

## ADR-07 · MCP 商业服务边界

提案 · 2026-12-13 · Founder 建议（D025）。

| 能力 | 本地开源版（现行目标） | 商业云端版（另批） |
| --- | --- | --- |
| Transport | STDIO | Streamable HTTP |
| 身份认证 | 本地用户 / 配对凭证 | OAuth（按 MCP 协议版本：资源元数据发现 + Token 校验） |
| 数据范围 | 本地价值库 | 个人、团队、授权公共网络 |
| 权限 | 基础 read / request_write + 逐笔批准 | Scope + RBAC |
| 限流 | 本地控制 | Rate Limiting |
| 用量 | 可选 | 必须（api_usage / Metering） |
| 计费 | 无 | Quota / Billing |
| 审计 | 本地日志 | 完整操作审计 |

**Scope 建议：** `objects:read`、`endorsements:read`、`endorsements:write`、`profile:read`、`discovery:read`、`graph:read`、`analytics:read`。获得 read **不得**自动获得 write、撤回或公开分享。每个 Agent 可独立权限、调用额度与授权生命周期。本地可先用粗粒度 scopes 映射到上述集合；云端收紧。禁止自造 OAuth 替代协议。

## ADR-08 · 分层计算与 GitHub 成本

提案 · 2026-12-13 · Founder 建议（D026）。

| 场景 | 策略 |
| --- | --- |
| 用户点赞 / 认可 | 实时写入状态 + 事件 |
| 个人兴趣画像 | 增量计算（事件驱动失效后再算） |
| GitHub Star 同步 | 用户触发或低频；分页、限流、ETag/条件请求（304 不耗主限额） |
| 用户相似度 | 异步批量；共同对象索引，禁止全量两两 |
| 对象相似度 | 稀疏矩阵 + Top-K 预计算 |
| 个性化推荐 | 候选集预计算 + 实时轻量排序 |
| 群体趋势 | 定时聚合 |
| MCP 查询 | **优先读已计算结果** |
| AI 内容理解 | 调用方自行承担费用与配额 |

相似度与图谱随规模增长必须走稀疏/候选过滤，避免 O(n²)。Importer 使用稳定 GitHub repository id，保留 Star 时间戳；条件请求与限流处理为必选项（实现可分阶段补全 ETag）。

## 单独授权事项

对外开源范围与许可证、品牌与域名注册、公开仓库或发布、云部署与预算、真实共享用途和商业数据授权、正式定价与收款各自需 Founder 决策。P1 评审放行仅覆盖本地开发。
