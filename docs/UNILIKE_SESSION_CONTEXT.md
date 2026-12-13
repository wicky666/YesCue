# UniLike — 创始讨论纪要与产品研发上下文

> **Bookmark Everything → Endorse Everything**  
> **Like Anything. Discover What Matters.**  
> Give AI Access to Human Judgment.

| 文档属性 | 内容 |
|---|---|
| 文档名称 | UniLike Founding Session & Product Context |
| 版本 | v0.1 |
| 日期 | 2026-12-12 |
| 建议路径 | `docs/UNILIKE_SESSION_CONTEXT.md` |
| 面向读者 | Founder、Codex、Cursor、未来项目贡献者 |
| 文档性质 | 创始讨论的结构化整理、初版研发上下文；不是已经验收的 PRD 或技术实现 |
| 产品状态 | 概念设计与初版筹备阶段；尚未在本次对话中创建仓库、实现或测试代码 |

---

## 0. 如何使用本文档

本文档将此前围绕全量赞（UniLike）的连续讨论整理为可长期维护的项目知识。它记录的不仅是最终方案，还包括为什么放弃其他方案、核心假设和风险。Codex 和 Cursor 应先阅读本文件，再编写 PRD、架构文档、数据模型和开发任务。

本文使用以下状态，避免把创始讨论中的想法当作已实现事实：

- **[已认同]**：Founder 已明确认可的方向或提出的约束。
- **[建议基线]**：此前讨论形成的初版方案，建议执行；仍可由 Founder 调整。
- **[待验证]**：商业、算法、第三方权限或技术假设，必须通过实测验证。
- **[暂缓]**：保留为未来方向，不进入当前开发范围。

如后续 `PRD.md`、`ARCHITECTURE.md`、`MCP_SPEC.md` 与本文件有冲突，应以 Founder 明确批准的最新决策为准，并更新决策日志。不得静默改变产品方向。

## 1. 一页理解 UniLike

### 1.1 产品定义

**[已认同]** 参考 Karakeep 的「Bookmark Everything」，构建「Endorse Everything」。UniLike 是一个独立于内容平台的多维价值认可与关系发现系统，面向人类和 AI Agent，允许记录、查询、计算、复用真实的价值认可关系。

| 维度 | 定义 |
|---|---|
| 产品名称 | UniLike（全量赞，暂定；品牌及域名可用性尚未确认） |
| 产品理念 | Bookmark Everything → Endorse Everything |
| 英文 Slogan | Like Anything. Discover What Matters. |
| 长期定位 | The Universal Value Network for AI |
| 第一款垂直产品 | UniLike Scout（暂定），开源项目价值发现 |
| 初期用户 | 独立开发者、AI 工程师、创业者、重度 AI 用户 |
| 核心入口 | MCP、Web；未来可增加浏览器插件、移动分享及 REST API 客户端 |
| 核心能力 | 通用对象标识、多维认可、关系计算、个性化发现、授权检索 |
| 核心数据 | 谁，在何时，以什么维度及理由，认可了哪个对象；以及后续验证结果 |
| 初版成本约束 | 不承担付费大模型推理，不依赖 X API，不进行全网抓取 |
| 长期商业模式 | 托管与专业订阅、价值发现、授权聚合数据服务、专业价值库交易 |
| 长期壁垒假设 | 真实、独特、长期积累、用户授权的价值关系网络和反馈数据 |

### 1.2 一句话区分我们与其他产品

- GitHub 提供项目及 Star 等原生行为；UniLike 将允许使用的行为信号转化为个性化发现，并积累独立的认可理由和反馈。
- Karakeep 主要回答「我保存过什么」；UniLike 希望回答「我或我信任的人认可什么、为什么认可，以及还应该发现什么」。
- 大模型可以评价一个给定项目，但不能仅凭模型参数准确知道某个用户在 UniLike 中最近认可了哪些对象、其他授权贡献者的真实行为、历史反馈和后续结果。
- MCP 是访问这些外部事实及执行持久化操作的入口，不是数据本身，也不是天然技术壁垒。其他授权接口同样可访问；不能声称只有 MCP 在技术上才可能做到。

### 1.3 核心闭环

```mermaid
flowchart LR
    A[用户导入或主动认可] --> B[通用对象标准化]
    B --> C[价值关系数据库]
    C --> D[画像与关系计算]
    D --> E[个性化发现]
    E --> F[AI 通过 MCP 检索与分析]
    F --> G[用户验证、反馈或新增认可]
    G --> C
```

UniLike 提供真实关系和可复用信号；调用者自己的大模型负责理解、推理与进一步分析。用户通过每次使用获得即时收益，而不是仅为平台贡献数据。

## 2. 创始讨论演进与关键决策

| 阶段 | 原始问题 | 形成的认识 |
|---|---|---|
| 01 | 什么是全量赞？ | 不限于布尔点赞，支持任意对象及不同认可维度。 |
| 02 | 能不能成为 AI 调用的产品？ | 将认可作为结构化、可持久化、可检索的原子能力，通过 MCP/API 暴露。 |
| 03 | 如何与 X 集成并盈利？ | 信息发现、价值记忆、专业判断和数据检索可能创造价值；自动化点赞本身不是商业目标。 |
| 04 | 我们承担不起大量 API 成本 | 不做全网数据供应商；由用户或 Agent 主动贡献，调用方承担推理成本。 |
| 05 | 大模型无法替代的能力是什么？ | 不是模型打分，而是独立于模型的真实认可关系、授权状态和历史反馈。 |
| 06 | 如何从零构建？ | 统一对象模型、核心关系引擎、MCP、本地优先、先垂直后通用。 |
| 07 | GitHub 有哪些参考项目？ | Nostr、Karakeep、OpenRank、Brainstorm 等已实现部分能力；组合借鉴，不宣称基础功能独创。 |
| 08 | Karakeep 是否商用？ | 学习开源获客、付费托管、极简体验及 MCP 接入；不复刻其收藏产品。 |
| 09 | 第三方会开放点赞记录吗？ | 平台之间差异大，不能依赖平台开放。GitHub Star 适合作为初期数据入口。 |
| 10 | Star 导入后能生产什么？ | 兴趣画像、共同认可、相似用户/项目、个性化发现、早期关注信号。 |
| 11 | 项目火了如何商业化？ | 免费核心工具 + 云端订阅 + 专业发现 + 企业情报 + MCP 服务；按真实需求而非 Stars 里程碑决定。 |
| 12 | 如何启动 Codex + Cursor？ | Founder 决策，Codex 做核心和接口，Cursor 做前端；用共享文档、分支和验收标准控制重复开发。 |

### 2.1 不可偏离的产品原则

1. **MCP First**：核心能力从设计起即能由外部 AI 调用，不是先做 UI 再简单包一层 MCP。
2. **Data First**：真实价值关系及反馈优先，严禁 AI 批量生成虚假人类认可。
3. **Zero Paid LLM Dependency**：初版核心链路不需要平台调用付费大模型；不要求调用者的 AI 免费。
4. **Universal Object Model**：GitHub 是第一块试验田，不是产品架构的边界。
5. **User-owned, permissioned data**：默认私有，授权共享、撤销、导出、删除，不以锁定用户为壁垒。
6. **Value over Popularity**：Star 数量、共同关注与商业价值、专业能力之间不能直接画等号。
7. **Open-source Growth**：建议开源基础能力以获取用户，商业服务的边界及许可证由 Founder 决定。
8. **Low Cost & Small Team**：先验证即时价值，不提前承担重型采集、基础设施与复杂算法成本。

## 3. 什么是“全量赞”（Endorse Everything）

传统点赞通常是某个平台内用户与内容之间的一种布尔关系。UniLike 将其抽象为跨平台的价值关系记录，允许多个维度、理由、来源、时间和可见范围。

### 3.1 对象范围

| 对象 | 示例维度 | 初版范围 |
|---|---|---|
| GitHub Repository | 技术价值、实际使用、商业潜力、值得研究 | 主场景 |
| 任意 URL / 网页 | 认知价值、值得深读、原创性 | 通用对象模型支持；手工提交最小能力 |
| X 帖子 / 作者 | 观点认同、信息增量、值得追踪 | 数据接入暂缓 |
| AI 工具 / Agent | 易用性、可靠性、实用价值 | 后续拓展 |
| 产品 / 公司 | 产品体验、创新性、商业价值 | 后续拓展 |
| 创业 Idea / 自定义对象 | 可行性、市场需求、验证状态 | 后续拓展 |
| 代码 / 技术方案 | 可维护性、性能、实际适用性 | 后续拓展 |

不应一开始就开发全球通用对象本体（ontology）。先使 schema 可扩展，逐渐补充具体对象适配器。

### 3.2 认可维度

建议第一版内置少量稳定的语义标签：`general`（一般认可）、`technical_value`、`commercial_potential`、`worth_studying`、`used_in_practice`、`useful`。可追加原创性、认知价值、值得追踪等维度。

- 一键认可默认只产生一般认可，不要求用户填写评分、理由或六个标签。
- 多维认可为可选增强能力；理由可由用户写入或由 AI 在用户确认后记录。
- GitHub Star 导入不自动生成技术价值或商业潜力标签，也不推断用户实际使用过项目。
- 「收藏」「关注」「认可」「使用过」「已验证」是不同信号，不能混作同一评价强度。
- 评分、负面反馈和维度权重可后续引入；初版优先保留原始事件与语义。

## 4. 数据来源与冷启动策略

### 4.1 四种来源的含义

| 来源标识（建议） | 说明 | 是否计入真人主动认可 |
|---|---|---|
| `native_star` / `native_like` | 经合法方式导入的第三方原生行为 | 单独统计，不能自动视为 UniLike 多维认可 |
| `human_direct` | 用户在 UniLike 主动认可 | 是 |
| `user_directed_agent` | Agent 根据用户明确指令记录 | 可单独展示为用户授权的认可，不冒充直接点击 |
| `ai_independent` | 模型自行评价 | 否；单独展示，默认不参与真人共识计算 |

记录行为主体、实际写入主体与所属账户，避免 AI 批量写入或重复导入导致假人气。对于用户指令型写入，应有清晰授权边界；服务端从认证信息获取身份，不信任客户端自报 user ID。

### 4.2 数据接入策略

| 平台或途径 | 方向 | 阶段 |
|---|---|---|
| GitHub | 通过官方 REST API 导入用户 Star；必要时支持用户提供合法导出文件 | P0 |
| UniLike Web | 用户主动提交对象及认可理由 | P0 |
| MCP | 用户授权 Agent 持久化认可、读取个人价值库 | P0 |
| Chrome Extension | 用户主动点击 UniLike 按钮获取当前页面 URL | 后续版本 |
| X | 用户主动提交链接；研究合法档案导入与授权 API | 暂缓 |
| Bluesky / Nostr | 研究开放协议、可用权限及数据用途 | 暂缓 |
| YouTube / 微信 / 小红书 | 逐一验证官方 API 或主动分享路径 | 暂缓 |

此前讨论了利用浏览器观察第三方原生点赞事件的技术可能性，但由于 DOM 易变、移动端覆盖不足、用户授权不等于平台授权，**不作为初版方案**。不做第三方自动点赞或后台抓取。X 的 API、费用和数据使用许可应在真正接入时重新查证，不作为成本计划的依据。

### 4.3 GitHub Star Importer

官方接口参考：<https://docs.github.com/en/rest/activity/starring>

建议使用 `GET /users/{username}/starred` 或针对经认证用户的适用端点；为获取 Star 时间，按官方文档选择对应媒体类型（例如 `application/vnd.github.star+json`）。编码前核对当前 API 版本、权限、响应结构及限流。

优先保留：

- 用户稳定 ID（与 UniLike 身份映射）及仓库稳定 ID；仓库全名、原始 URL、描述、Topics、语言、许可证、当前 Star 数、元数据观察时间等可用字段。
- `starred_at`（来源提供的原生 Star 时间）和 `imported_at`（导入时间），区分两者。
- 导入来源、导入批次、数据可见范围、错误/部分成功信息。

实现要求：分页、限流处理、退避重试、幂等、重复导入、仓库重命名、网络失败、导入进度及用户取消。同步成功且覆盖完整时才对消失的 Star 做撤销判断；部分同步失败不得误删。个人导入默认私有；若用户导入不属于自己的公开列表，不能据此冒充列表主人或自动加入公共画像网络。

**注意：** GitHub 当前公开的 Star 数不等于用户当时 Star 时的热度；历史热度需要历史快照或其他合法来源。Star 是兴趣信号，不是专业背书或项目质量证明。

### 4.4 冷启动的关键矛盾

一个用户导入自己的 Star，可以构建个人画像，但**不能只从这一个人的已收藏项目推导出真正的新项目或跨用户共同认可关系**。因此分阶段建立候选集：

- 本地单用户：用个人画像、搜索和可解释的相关项目整理提供即时收益；无新候选数据时明确返回“候选不足”。
- 冷启动测试：邀请少量真实用户授权共享必要的 Star 关系或直接认可；允许用户主动输入候选仓库，使用合规且小范围的公开项目元数据检索补充候选。
- 群体发现：积累真实的重叠认可关系之后，提供协同过滤与群体推荐。返回覆盖率、样本数及证据；不得拿虚构群体填空。

此前示例「100 人 × 每人 500 Star = 50,000 条关系」只是规模情景，不是实际数据；原始 Star 关系与经过授权公开的关系数也不相等。

## 5. UniLike Core Engine：把 Star 转化为数据产品

### 5.1 模块职责

| 引擎 | 输入 | 输出 | 阶段 |
|---|---|---|---|
| Object Engine | 外部 ID、URL、对象元数据 | 稳定对象标识、别名、去重 | Phase 1 |
| Endorsement Engine | 用户行为、维度、理由 | 可追溯的价值关系 | Phase 1 |
| Profile Engine | 个人授权行为、Topics、语言 | 兴趣主题、行为时间分布 | Phase 1 |
| Graph Engine | 授权用户—对象关系 | 共同认可、相似用户、相似对象 | Phase 2 |
| Discovery Engine | 画像、候选集、关系图 | 可解释的新项目推荐 | Phase 2 |
| Signal / Trust Engine | 历史快照、反馈、验证结果 | 趋势及领域信誉 | Phase 3+ |
| Access Engine | 认证、共享范围、撤销状态 | 安全的数据读写和授权聚合 | Phase 1 基础能力 |

### 5.2 六类数据资产

1. **Interest Profile**：基于 Star、主题、语言和时间权重计算兴趣分布。它是推断结果，不代表用户真实身份、专业能力或价值观的全面描述。
2. **User Similarity Graph**：用真实授权的项目重叠关系发现兴趣相近的开发者；相似不等于信任。
3. **Object Graph**：同一批用户共同关注的项目形成关联；可能是竞品、互补工具或同一生态，具体关系类型需额外验证。
4. **Early Discovery Signals**：特定群体近期关注、整体热度较低的项目。作为研究线索，不直接输出投资或商业成功结论。
5. **Discoverer Reputation**：对发现者历史判断与真实结果进行验证，含失败案例；不是简单以 GitHub 粉丝数或身份作为质量权重。
6. **Trend Signals**：固定群体的关注变化、时间窗口增长和主题结构变化，控制样本偏差和覆盖率。

### 5.3 可解释的初版算法

**[建议基线]** 使用 SQL 与普通数学计算，不需要付费 LLM、embedding API 或 GPU。

- Profile：统计 Topics / Language 频次，后续可使用 IDF 降低泛化标签权重、时间衰减提高近期信号权重。
- User similarity：Jaccard 或 Cosine；对于集合 A、B，Jaccard = `|A ∩ B| / |A ∪ B|`。空集合返回未定义或 0，并在契约中固定。
- Item similarity：共现次数、Jaccard、Cosine 或对流行度归一化后的共现统计；仅在授权数据范围内计算。
- Recommendation：基于相似用户对候选项目的认可、兴趣主题重叠、近期性；排除已认可项目。初版可用简单加权排序，返回各分量和样本数。
- 早期关注：比较选定群体的认可数量/比例、观察窗口及当期公开项目热度；样本太少时不输出可靠性过高的排名。
- Trend / Trust：后续研究 PageRank、EigenTrust、时间序列等算法，不在 V0.1 宣称已经拥有专家信誉或预测能力。

建议 V0.1 的推荐返回解释：`reason_codes`、`matched_topics`、`support_count`、`data_scope`、`algorithm_version`、`as_of`。使用固定 fixture 验证排序与权限隔离，再用真实用户验证是否有发现价值。

### 5.4 一个真正的 MCP 调用场景

用户对 Codex 或支持 MCP 的 AI 说：

> 找出我没有 Star 过、与我近期 Agent/MCP 兴趣相符、且受到其他授权开发者关注的 GitHub 项目。解释推荐理由，再由你评估商业化可能性。

UniLike 返回候选对象、关联信号及来源；AI 负责进一步阅读和研究。没有足够授权群体数据时，返回个人画像匹配结果并清楚标明，不编造群体背书。

## 6. 数据模型与协议设计

以下为概念基线，不是已冻结 SQL DDL。Codex 应据此编制数据字典、迁移、约束、删除策略和实际 ORM 实现。

```mermaid
erDiagram
    IDENTITIES ||--o{ ENDORSEMENTS : owns
    OBJECTS ||--o{ ENDORSEMENTS : receives
    ENDORSEMENTS ||--o{ ENDORSEMENT_VALUES : includes
    DIMENSIONS ||--o{ ENDORSEMENT_VALUES : defines
    ENDORSEMENTS ||--o{ ENDORSEMENT_HISTORY : records
    OBJECTS ||--o{ OBJECT_ALIASES : has
    IDENTITIES ||--o{ IMPORT_RUNS : starts
```

| 表 | 关键字段（建议） | 主要职责 |
|---|---|---|
| `identities` | id, type, provider, provider_subject, owner_id, created_at | 人类、Agent、外部身份映射 |
| `objects` | id, type, canonical_key, source, external_id, url, title, metadata, observed_at | 对象标准化与元数据 |
| `object_aliases` | object_id, alias_key, source | URL 别名、仓库重命名、规范化映射 |
| `endorsements` | id, owner_id, actor_id, object_id, source_type, source_event_id, reason, visibility, status, occurred_at, created_at, updated_at | 认可关系及来源 |
| `dimensions` | id, key, label, description | 可扩展语义维度 |
| `endorsement_values` | endorsement_id, dimension_id, optional_value | 多维认可关联 |
| `endorsement_history` | endorsement_id, action, actor_id, occurred_at, changes | 创建、修改、撤销的事件历史 |
| `import_runs` | owner_id, provider, status, counts, cursor, started_at, finished_at | 导入审计、分页及重试 |

关键约束：

- 对象 `canonical_key` 唯一；GitHub 优先使用稳定 repository ID，`owner/repo` 是可变别名。
- 用户、对象、来源类型之间的幂等键需明确；native Star 与 human endorsement 可并存，不重复计算同一来源关系。
- 用户撤销后，所有权限范围内的查询、聚合和缓存应一致更新。可保留最小审计记录，但个人删除请求应遵循清晰的数据保留策略，避免审计历史变成无法删除的隐私记录。
- `occurred_at`、`imported_at`、`created_at` 和元数据观察时间不可混用。统一 UTC 存储。
- 用户数据隔离、授权范围、来源证据、算法版本均应从第一版考虑。

### 6.1 Canonical Object ID

```text
github:repository:<stable_repository_id>
x:post:<post_id>
web:<normalized_url>
idea:<uuid>
agent:<namespace>/<identifier>
```

GitHub 仓库名和 URL 可作为别名解析。普通 URL 只移除确认无语义的跟踪参数，不可盲目丢弃所有 query string、路径大小写或 fragment；解析规则按平台定义。初版 URL 写入无需主动抓取页面，避免 SSRF、恶意内容及额外成本。

### 6.2 Universal Like Protocol（ULP，内部暂名）

```json
{
  "object": {
    "type": "repository",
    "url": "https://github.com/example/demo"
  },
  "dimensions": ["technical_value", "worth_studying"],
  "reason": "值得验证其在企业 Agent 工作流中的适用性",
  "visibility": "private",
  "source_type": "user_directed_agent",
  "idempotency_key": "example-request-001"
}
```

这是演示负载，不是已实现接口。服务端负责验证身份、来源权限、对象规范化及幂等，不能仅靠请求中的 `source_type` 判定真人背书。对于人工提交和 Agent 写入，应有区分明确的权限与审计机制。

## 7. MCP First：对 AI 暴露的能力

### 7.1 初版 MCP Tools

| Tool | 功能 | 阶段 |
|---|---|---|
| `unilike_endorse` | 创建或幂等更新认可关系 | Phase 1 |
| `unilike_revoke` | 撤回指定认可 | Phase 1 |
| `unilike_get` | 获取授权对象与认可详情 | Phase 1 |
| `unilike_search` | 按对象、维度、时间、来源、范围检索 | Phase 1 |
| `unilike_get_profile` | 获取个人兴趣画像及证据 | Phase 1 |
| `unilike_discover` | 从合法候选集及授权关系发现未认可对象 | Phase 2 |
| `unilike_find_related` | 查询项目共现或相关对象 | Phase 2 |
| `unilike_find_similar_users` | 查询授权且允许展示的相似用户 | Phase 2+ |
| `unilike_compare` | 比较对象的认可分布和覆盖 | Phase 2+ |
| `unilike_get_trends` | 检索历史趋势 | Phase 3+ |
| `unilike_get_reputation` | 查询已验证的领域信誉 | Phase 3+ |

同一核心服务层被 REST API 与 MCP 复用；禁止复制两套业务规则。

### 7.2 接口契约

- 每个 Tool 定义 JSON Schema、输入输出、分页、范围、错误码、权限及写入副作用。
- 搜索默认仅返回调用者有权访问的记录；公共共享不是自动公开全部个人历史。
- 结构化返回对象 ID、来源、证据、时间、可见范围；排序输出注明算法和数据覆盖。
- 写入操作必须可审计、幂等；撤销只作用于有权管理的关系。
- 先实现本地 STDIO MCP（Codex 优先验证），远程 Streamable HTTP 和 OAuth 等后续部署再做。
- 本地阶段仅绑定 loopback，明确本地身份边界；在任何多用户或外网部署前实现真正的认证、授权隔离、限流及密钥管理。
- 客户端和 SDK 支持状态随版本变化，开发时查看官方文档并锁定兼容版本。不要假设任意 ChatGPT/Grok/Claude 账号都支持同一组自定义 MCP 读写功能。

## 8. Karakeep 与开源参考项目

### 8.1 Karakeep：产品体验和商业化参考

官方站点：<https://karakeep.com/>  
GitHub：<https://github.com/karakeep-app/karakeep>  
MCP 文档：<https://docs.karakeep.com/integrations/mcp/>  
MCP 代码入口（待核对当前目录）：<https://github.com/karakeep-app/karakeep/tree/main/apps/mcp>  
定价入口：<https://karakeep.com/pricing/>

此前调研结论：Karakeep 是收藏万物、标签、检索、归档、分享及 AI/MCP 集成方向的参考项目；其开源自部署加官方托管的路径值得研究。历史讨论中的 Stars、价格、版本、贡献者数量和企业功能均为当时参考信息，不应写入 UniLike 的当前 PRD 作为未经复核的事实，也不能据此推断 Karakeep 营收或盈利。

| 能力 | Karakeep 的参考价值 | UniLike 策略 |
|---|---|---|
| 对象收藏、搜索 | 极简数据入口与使用习惯 | 改为认可关系；保留可搜索价值库 |
| Tags / Lists | 信息整理和分类 | 多维语义、可共享价值库 |
| MCP | AI 读写持久数据的交互范式 | 自主实现认可、关系发现 Tool |
| 网页存档、OCR、阅读模式 | 功能丰富，但成本与范围较大 | 初版不做 |
| AI 自动分类与摘要 | 可提升体验 | 不由平台承担付费推理；初版用原生元数据 |
| 多端及插件 | 降低数据入口摩擦 | 初版 Web/MCP；插件和移动端后续 |
| 云端托管 | 商业化参考 | 先验证留存，再做付费托管 |

**许可证提醒**：Karakeep 此前被讨论为 AGPL-3.0 项目。直接复用、修改并作为网络服务运行可能触发相应源代码提供义务；不能仅因开源就认定允许无条件闭源商业化。需以锁定 commit 的 LICENSE 为准，优先借鉴产品和架构思想、独立编写业务代码。涉及实质性复用时建立许可证清单并视情况寻求专业法律意见。

### 8.2 其他参考项目

| 项目 | 链接 | 优先研究内容 |
|---|---|---|
| Nostr NIPs | <https://github.com/nostr-protocol/nips> | NIP-01 事件模型，NIP-25 reactions，NIP-73 外部对象标识，NIP-85 可信声明；核对当前规范 |
| OpenRank algorithms | <https://github.com/openrankprotocol/algos> | 图谱排序、信誉计算；Phase 2+ |
| Brainstorm | <https://github.com/Pretty-Good-Freedom-Tech/brainstorm> | 个性化信任图谱、GrapeRank 等思路；核对状态和许可证 |
| Linkding | <https://github.com/sissbruecker/linkding> | 极简数据管理、自部署体验 |
| Hypothesis | <https://github.com/hypothesis/h> | 跨网页标注和独立于原站的关系 |
| Dokieli | <https://github.com/linkeddata/dokieli> | 跨网站社交/标注思想 |
| EAS | <https://github.com/ethereum-attestation-service/eas-contracts> | 结构化可验证声明；不意味着初版需要区块链 |
| MCP Python SDK | <https://github.com/modelcontextprotocol/python-sdk> | 优先使用官方 SDK 和兼容版本 |
| FastMCP | <https://github.com/PrefectHQ/fastmcp> | 可替代 SDK 集成方案；初版只选一套 |

此前也讨论了 TrustGraph 等同名项目；因存在项目名称和仓库归属歧义，必须由 Codex 先确认具体仓库确实对应“开放认可/信誉网络”而非其他同名 AI 项目，再写入依赖或竞品结论。

本节为研究入口清单，不代表已完成源码审计。Codex 应在 `docs/OPEN_SOURCE_RESEARCH.md` 中记录仓库 URL、commit SHA、实际文件路径、许可证、维护状态、可以借鉴的设计、复用限制和风险。未经验证的功能不要写成事实。

## 9. 初版架构及范围控制

### 9.1 Phase 1 与完整 V0.1 的关系

此前讨论过七个开发日验证首次闭环、90 天验证商业价值。本文件将其拆成 **Phase 0（初始化）→ Phase 1（个人真实闭环）→ Phase 2（群体发现，完整 V0.1）**。先完成 Phase 1，不能因愿景宏大而直接开发完整平台。

| 功能 | Phase 1 | Phase 2 | 暂缓 |
|---|:---:|:---:|:---:|
| GitHub Star 导入、同步及去重 | ✓ | 增强 | |
| 通用对象模型、URL 主动认可 | ✓ | | |
| 来源、可见范围、撤回、删除 | ✓ | 增强 | |
| 个人搜索及兴趣画像 | ✓ | 增强 | |
| REST API、本地 MCP | ✓ | 增加发现 Tool | |
| Web：My Likes / Import / Profile / MCP | ✓（极简） | | |
| 跨用户共享及候选发现 | 基础授权设计 | ✓ | |
| Discover / Value Graph 页面 | | ✓（按验证需要） | |
| X API / 浏览器插件 / 移动端 | | | ✓ |
| 完整信任算法 / 历史验证 / Marketplace | | | ✓ |
| 支付系统、AI 摘要、网页归档 | | | ✓ |

### 9.2 技术选型（建议基线）

| 层次 | 选型 |
|---|---|
| Frontend | Next.js + TypeScript + Tailwind CSS；shadcn/ui 按需使用 |
| Backend | Python + FastAPI |
| ORM / Migration | SQLAlchemy + Alembic |
| DB | SQLite 本地优先；多用户阶段按需要迁移 PostgreSQL |
| MCP | 官方 Python MCP SDK，先 STDIO |
| Algorithms | SQL/Python 标准库优先；NumPy/SciPy/NetworkX 按需 |
| Graph UI | React Flow 或简单列表/关系展示，复杂可视化延后 |
| Tests | Pytest；前端类型检查与 Playwright 关键 E2E |
| Deployment | 本地 Windows；Docker 作为可重复部署方式，后续引入 |
| Version control | Git/GitHub，独立参考仓库 |
| 禁止提前引入 | 付费 LLM API、向量库、GPU、Neo4j、Redis、微服务、Kubernetes、付费 X API |

### 9.3 架构图

```mermaid
flowchart TB
    WEB[Web UI] --> API[REST API]
    AGENT[External AI Agent] --> MCP[MCP Server]
    API --> CORE[Shared Application Services]
    MCP --> CORE
    GH[GitHub REST API] --> IMPORT[GitHub Import Adapter]
    IMPORT --> CORE
    CORE --> OBJ[Object Engine]
    CORE --> END[Endorsement Engine]
    CORE --> PROF[Profile Engine]
    CORE --> DISC[Graph / Discovery - Phase 2]
    CORE --> AUTH[Access Policy]
    OBJ --> DB[(SQLite / PostgreSQL)]
    END --> DB
    PROF --> DB
    DISC --> DB
```

### 9.4 目录建议

```text
UniLike/
├── AGENTS.md
├── README.md
├── ROADMAP.md
├── TASKS.md
├── .env.example
├── .gitignore
├── apps/
│   ├── web/
│   ├── api/
│   └── mcp/
├── core/
│   ├── identity/
│   ├── objects/
│   ├── endorsements/
│   ├── profile/
│   ├── graph/
│   └── discovery/
├── integrations/
│   └── github/
├── database/
│   └── migrations/
├── tests/
└── docs/
    ├── UNILIKE_SESSION_CONTEXT.md  # 本文件
    ├── PRODUCT_VISION.md
    ├── PRD.md
    ├── ARCHITECTURE.md
    ├── DATA_MODEL.md
    ├── MCP_SPEC.md
    ├── OPEN_SOURCE_RESEARCH.md
    └── DECISIONS.md
```

目录可按 Python 包安装、导入路径及前端构建工具的需要调整；避免不必要的 monorepo 工具链。不要把 Karakeep 参考代码复制进项目。

## 10. UI、用户旅程与产品体验

### 10.1 第一条用户旅程

1. 打开 UniLike，选择导入自己 GitHub 的 Star。
2. 查看导入数量、部分失败提示和对象列表。
3. 从其中选出一个项目，添加 `worth_studying` 或 `technical_value` 等维度及理由。
4. 查看 My Profile 中真实计算出的兴趣标签及对应项目。
5. 连接本地 MCP，用 AI 查询刚才的认可，再通过明确指令添加一条新认可。
6. Web 刷新后看到相同结果；应用重启后记录仍然存在。
7. Phase 2 从授权候选网络获取未收藏项目，记录是否值得进一步研究，形成发现反馈闭环。

### 10.2 页面范围

- **My Likes / Value Library**：列表、筛选、搜索、来源、时间、维度、理由、原始链接、撤回；导入行为与主动认可清楚区分。
- **Integrations**：GitHub 导入、进度、结果及错误；不暴露 Token。
- **My Profile**：真实 Topics、语言分布和时间窗口，展示样本与依据。
- **MCP Server**：本地配置指引、可用 Tools、实际连接/调用验证方法。
- **Discover（Phase 2）**：候选项目、推荐理由、样本量、已读/反馈；无数据时真实空状态。
- **Value Graph（Phase 2）**：可解释的关系视图，先表格或轻量展示，再决定是否做复杂图谱。

设计原则：开发者友好、极简、信息密度适中、深浅模式按实际需要；不要渐变色、堆砌卡片、虚构 KPI 或用假数据掩盖接口缺失。不要把六个页面的完成度当作产品价值已验证的证明。

## 11. 护城河及竞争判断

| 能力 | 可复制性 | 战略判断 |
|---|---|---|
| MCP Server、数据库 CRUD | 高 | 必要工程能力，不是壁垒 |
| 多维赞、统一协议 | 高 | 降低使用摩擦、促进互操作，不是独占资产 |
| GitHub 公开 Star 数据 | 高 | 冷启动素材；需遵守数据使用约束 |
| 相似度与推荐算法 | 高 | 基础能力；需持续证明有效性 |
| 跨平台对象标准化与长期维护 | 中等 | 工程积累，潜在辅助壁垒 |
| 一手认可理由、实际使用及反馈 | 较难直接复制 | 潜在独有数据资产 |
| 用户自愿共享的信任与认可关系 | 较难直接复制 | 潜在网络效应 |
| 经验证的历史判断与结果 | 需要时间与真实反馈 | 潜在长期壁垒 |

**最重要的产品检验：** 如果竞争者复制我们的全部开源代码，是否仍无法提供同样质量的结果？若答案仅因为他们没有我们的公开 GitHub Star 副本，则壁垒很弱。若答案来自真实贡献者、独有反馈、可解释的关系数据及更优发现效果，才可能形成壁垒。

用户有权导出和删除数据，不应将“不允许迁移”作为护城河。数据网络的真正优势在于持续贡献与使用价值，而非锁定。

### 11.1 与普通 AI Memory / Bookmark 的区分

个人记忆和收藏是单用户冷启动价值，但不能是 UniLike 的终局。如果 Phase 2 无法证明其他人的认可关系能改善发现效果，项目就可能退化为 Karakeep、Readwise 或其他工具已经覆盖的收藏/记忆场景。

## 12. 商业模式与增长路径

### 12.1 候选收入来源

以下为此前讨论的试验定价及方向，未获真实订单验证，不是产品正式价格。

| 产品 | 客户 | 付费理由 | 试验价格（USD） |
|---|---|---|---|
| UniLike Pro | 独立开发者、创业者 | 个性化项目发现、云端同步、追踪 | $9.9/月 |
| UniLike Radar | 技术研究者、内容创作者 | 主题趋势、低热度高相关项目发现 | $29/月 |
| UniLike MCP Cloud | Agent 开发者 | 托管、专业关系查询、合理调用额度 | $19–99/月 |
| UniLike Promotion | 开发者工具厂商 | 明确标注的推广、面向自愿参与用户 | $99–999/次 |
| UniLike Intelligence | 科技企业、研究团队 | 授权聚合的技术生态和趋势分析 | $299–1,999/月 |
| UniLike Marketplace | 专业研究者与订阅者 | 订阅原创、持续更新的价值库 | 佣金 15%–20% |

### 12.2 商业化优先顺序（建议）

先验证个人项目发现价值和愿意付费的用户；再推出低成本托管/订阅；有可信且足够规模的聚合数据时探索专业 MCP 与情报服务。推广必须标注赞助并和自然推荐完全分离，不出售个人信息，不对未经授权的人做定向营销。Marketplace 在出现真实供需之后再开发。

可参考 Karakeep 的开源获客与托管服务，但最终开源范围、商业服务及许可证尚未冻结。GitHub Stars 代表项目关注，并不等于安装、活跃、留存、付费或数据共享授权。

### 12.3 示例收入情景（非预测）

假设 20,000 MAU，3% 购买 $9.9/月个人订阅；10 家企业以 $499/月订阅；每月 10 个 $299 推广订单：

| 来源 | 月收入 |
|---|---:|
| 个人订阅：600 × $9.9 | $5,940 |
| 企业订阅：10 × $499 | $4,990 |
| 推广：10 × $299 | $2,990 |
| 合计 | $13,920 |

该情景仅是算术演示，未扣除运营、服务器、安全、人工、获客、税费等成本；没有证明转化率或订单量。推广收入不一定是稳定经常性收入，不应直接当作 MRR。

### 12.4 初期预算原则

- 本地开发新增基础设施支出接近零（不含已有 Codex、Cursor 订阅与开发时间）。
- 小规模云端试验的建议预算上限为 $30/月；此前估计 $6–22/月，属于假设，并非已核价服务商报价。
- 不为付费 LLM API、X API、全网数据采购付费。GitHub API 仍存在限流、认证和政策约束，不能当作无限资源。
- 规模增长后的服务器、数据库、备份、身份认证、网络安全与客服会产生真实成本。

## 13. 研发计划与验收标准

### 13.1 Phase 0：初始化与参考项目调研

交付：`AGENTS.md`、`README.md`、`PRODUCT_VISION.md`、`PRD.md`、`ARCHITECTURE.md`、`DATA_MODEL.md`、`MCP_SPEC.md`、`OPEN_SOURCE_RESEARCH.md`、`DECISIONS.md`、`ROADMAP.md`、`TASKS.md`。

必须做到：明确范围与非目标；检查本地开发环境；确认参考仓库与 commit；冻结数据来源/权限含义；定义 API/MCP 契约及验收任务；记录尚未解决的风险。不要求为了写文档而重复本文件的全部内容，可引用本文件并维护差异。

### 13.2 Phase 1：七个开发日目标（计划，不是承诺）

| 开发日 | 主要工作 | 验收 |
|---|---|---|
| Day 1 | Phase 0 | 需求、架构、数据模型和任务可供 Review |
| Day 2 | DB / Object / Endorsement | 可迁移、幂等创建、身份与来源约束 |
| Day 3 | GitHub Importer | 导入真实 Star，分页、去重、失败处理 |
| Day 4 | REST / Profile | 查询、认可、撤回、真实兴趣统计 |
| Day 5 | MCP | 客户端真实读写同一 DB |
| Day 6 | Web | 价值库、导入、画像、MCP 指引 |
| Day 7 | E2E | 真实数据闭环、持久化、权限检查、问题清单 |

### 13.3 Phase 2：群体发现及价值验证

引入真实且授权的候选数据，计算相似度、共同认可、推荐；验证系统推荐是否比单纯 GitHub 搜索/Trending/普通内容匹配找到更多用户认为值得研究的新项目。为推荐提供解释和反馈入口，不用模拟分数冒充线上信号。

### 13.4 90 天商业验证建议

| 时间 | 目标（待 Founder 确认） |
|---|---|
| Day 7–14 | 第一条真实 Star/认可数据持久化并可通过 MCP 查询 |
| Day 30 | 两个兼容 AI 客户端读写同一个价值库；最小可用 Web |
| Day 45 | 招募 20 名真实种子用户 |
| Day 60 | 1,000 条真实认可关系（按来源和共享状态分别统计） |
| Day 75 | 初步验证跨用户关系对项目发现有增量价值 |
| Day 90 | 争取 10 名真实付费用户；如无则重新评估付费理由 |

这些是内部目标，不是市场预测。不要为了达到数字而伪造用户、模拟真实行为或要求用户不必要地公开私人历史。

### 13.5 必须具备的测试

- Object：同一 GitHub repo 的 URL 别名、仓库重命名及稳定 ID 去重。
- Importer：分页、限流、重试、重复导入、网络失败、部分成功；原生 Star 不生成未经确认的认可维度。
- Endorsement：创建、查询、更新、撤销；不同来源正确区分；应用重启数据仍存在。
- Permissions：默认私有、用户身份不能伪造、其他身份无法访问或撤销私有记录、授权撤销后不继续出现在共享结果。
- REST/MCP：相同输入获得一致业务结果；真实 MCP 客户端通过 STDIO 完成读写，检查异常及错误提示。
- Profile：固定样本可解释，空数据、缺失标签、时间边界明确。
- Discovery（Phase 2）：候选来源合法，排除已认可项目、权限过滤、同样输入结果可复现、低样本明示，拒绝虚构共识。
- Frontend：真实 API、加载与空状态、错误状态；构建及类型检查通过。

自动化测试可以用 fixture/mock 测边界，但**模拟测试不能替代真实 GitHub 导入与真实 MCP 端到端验收**。报告中分别标注两者。

### 13.6 核心指标（不要以 Stars 代替）

- Activation：完成真实导入，并至少完成一次查询或新增认可的用户比例。
- Retention：7/30 日复用个人库或发现能力的比例。
- MCP Usage：真实读写调用量、成功率、活跃连接用户数。
- First-party Contribution：主动认可、理由、真实反馈数；单列第三方导入和 AI 独立评价。
- Discovery Quality：Top-K 中用户认为新颖且值得研究的项目比例、与基线的对照、候选覆盖率及有效样本数。
- Willingness to Pay：真实支付、续费、访谈中愿意为哪一种能力付费。
- Cost per Active User：服务器、存储、计算、数据访问成本，是否符合小团队约束。

## 14. Codex + Cursor 协同研发规范

### 14.1 角色划分

| 角色 | 责任 |
|---|---|
| Founder | 最终决策、范围、产品体验、用户招募、商业验证 |
| ChatGPT | 在对话中负责产品定义、架构评审、需求拆分、验收方案、风险分析 |
| Codex | 开源源码调研、数据模型、核心引擎、导入、API、MCP、算法和测试 |
| Cursor | 前端交互、类型化 API 联调、UI、可视化及前端 E2E |

ChatGPT 不会在本地或后台自动持续执行任务；代码实现、运行、部署与提交由用户或具备实际工作区权限的开发工具完成。

### 14.2 协同规则

- Codex 和 Cursor 统一读取 `AGENTS.md`、本文件、PRD、API/MCP 契约及 `TASKS.md`；不要维护两套相互冲突的需求。
- 一项任务一个负责人，避免两个工具同时修改同一文件；建议独立分支或 worktree，接口先约定后联调。
- Cursor 不静默修改核心 schema/业务规则；接口缺失提交任务给 Codex。Codex 不在未验证需求时批量增加前端页面。
- 每次任务完成记录代码路径、运行命令、测试结果、限制、下一步。测试失败要如实标明。
- 不提交 Token、API key、数据库私人内容或用户数据；使用 `.env.example` 和 `.gitignore`。
- 不自动推送公共仓库、不自动选择商业许可证、不执行对外部署或付费操作，除非 Founder 授权。
- 产品设计文档以中文为主，代码、API、数据库字段及公开 README 以英文为主。

### 14.3 本地启动示例（PowerShell）

在你选择的工作区父目录执行，两个仓库并列放置：

```powershell
New-Item -ItemType Directory -Path UniLike
Set-Location UniLike
git init
New-Item -ItemType Directory -Path docs
# 将本文件复制为 docs/UNILIKE_SESSION_CONTEXT.md
Set-Location ..
git clone --depth 1 https://github.com/karakeep-app/karakeep.git karakeep-reference
Set-Location UniLike
```

如果已存在项目目录或仓库，先检查当前状态，不覆盖现有文件。克隆参考仓库并不意味着同意复用其中代码。若尚未安装 Git/Python/Node.js，先由 Codex 检查并提供兼容版本及安装指引。

### 14.4 给 Codex 的启动指令（可复制）

```text
你是 UniLike 的首席架构师及核心研发工程师。当前目录为 UniLike 项目工作区。

首先完整阅读 docs/UNILIKE_SESSION_CONTEXT.md。它记录了 Founder 与 ChatGPT 的创始讨论、产品理念、MVP、数据来源、商业假设及技术约束。不要将建议基线或待验证内容当作已确认事实。

我们的产品理念是 Bookmark Everything → Endorse Everything。
参考 Karakeep 的产品体验和 MCP 设计，独立实现价值认可与发现能力，不复制 AGPL 业务代码，不做普通 AI 收藏夹。

请先检查本地环境和现有 Git 状态，完成 Phase 0：
1. 核对参考项目实际仓库、commit、许可证、关键源码路径；优先研究 Karakeep、Nostr 和官方 MCP Python SDK。
2. 按本文档生成或更新 AGENTS.md、README.md、PRD、ARCHITECTURE、DATA_MODEL、MCP_SPEC、OPEN_SOURCE_RESEARCH、DECISIONS、ROADMAP、TASKS 等项目文档。
3. 明确 Phase 1 与 Phase 2 边界、模块职责、API/MCP 契约、身份权限、导入幂等、数据删除及自动化测试标准。
4. 把需 Founder 确认的不可逆决策（开源许可证、公开发布、部署、付费支出等）单列；其余可逆技术细节可给出建议默认值。

完成 Phase 0 后，按已批准或可逆的建议基线实现 Phase 1 的最小真实链路：
GitHub Star Importer → Object/Endorsement Engine → Profile/Search → REST/MCP。
MCP 实现 endorse、revoke、get、search、get_profile。

使用 Python/FastAPI/SQLAlchemy/SQLite、官方 MCP Python SDK；不调用付费 LLM、不接 X API、不全网抓取、不提前做复杂图谱、移动端或收费系统。默认私有，严格区分 native Star、human direct、user-directed Agent 和 AI independent。

必须通过自动化测试并完成一次真实 GitHub 数据导入和真实 MCP 客户端读写；如果缺少授权或网络条件，明确记录阻塞，不要用 Mock 冒充实际验收。

每完成一项任务更新 TASKS.md，提供运行命令、测试证据、变更文件和待办。不要自行推送公网或消费付费资源。
```

### 14.5 给 Cursor 的启动指令（可复制）

```text
你是 UniLike 的前端负责人。先完整阅读 AGENTS.md、docs/UNILIKE_SESSION_CONTEXT.md、PRD、ARCHITECTURE、DATA_MODEL、MCP_SPEC 和现有 REST API 契约。

产品理念 Bookmark Everything → Endorse Everything。参考 Karakeep 的极简体验，但独立设计 UniLike，不复制源码。

使用 Next.js + TypeScript + Tailwind CSS，按需使用 shadcn/ui。Phase 1 只实现 My Likes、Integrations、My Profile、MCP Server 的可用页面，优先跑通真实 API。Discover / Value Graph 等 Phase 2 后端能力可用时再实现。

界面区分导入 Star、主动认可、AI 评价和可见范围，支持真实空状态、加载及错误。不要用 Mock 代替真实数据，不自行修改业务模型或权限规则，接口缺失记录到 TASKS.md。

完成构建、类型检查、关键端到端测试；报告实际结果、变更文件及待办。
```

## 15. 主要风险、待验证假设与停止条件

| 风险 | 验证或应对 |
|---|---|
| 用户为什么要再点一次 UniLike？ | 一键认可、即时个人收益、主动 Agent 写入；观察真实复用而不是问卷赞同 |
| 单用户缺少推荐候选 | 授权种子用户或受控候选集；无数据就明确告知 |
| GitHub 原生 Star 价值有限且可复制 | 主动沉淀理由、使用反馈、跨平台数据及关系结果 |
| AI 或刷赞污染信誉 | 来源分离、幂等、频率限制、人工/用户授权确认，后续建立反作弊 |
| 用户隐私及平台条款 | 默认私有，明确共享和删除；复核平台 API 及商业使用条件 |
| 大模型厂商内置 Memory/Bookmark | 必须证明跨用户发现和独有反馈带来额外价值 |
| 推荐算法不能超越基线 | 以真实用户盲评或对照实验评估；不要用自设评分证明自己 |
| 名称、商标、域名冲突 | 对外发布前核查 UniLike / UniLike Scout 名称可用性 |
| 开源许可证冲突 | 锁定 commit、许可证清单、独立实现，正式发布前确认许可策略 |
| 开源关注不转化为活跃及收入 | 看激活、复用、付费、成本，而不是只看 GitHub Stars |
| 开发范围失控 | Phase 1 验收前不增加付费、抓取、移动端、大规模图谱等 |

建议停止/调整条件：如果个人价值库无法产生持续使用，则先改善入口或验证其他垂直场景；如果群体关系不能提高项目发现效果，则不能宣称存在网络效应；如果多轮真实付费实验均没有需求，不提前投入大规模商业基础设施。停止条件的具体样本量和阈值应在实验开始前由 Founder 确认。

## 16. 初始决策日志（供 DECISIONS.md 继承）

| ID | 决策 | 状态 |
|---|---|---|
| D001 | 产品理念 Bookmark Everything → Endorse Everything | 已认同 |
| D002 | 不承担海量 API 和自有付费 LLM 推理成本 | 已认同 |
| D003 | Codex + Cursor 为初版开发工具 | 已认同 |
| D004 | MCP First；真实外部价值关系优先于 AI 评分 | 建议基线，与讨论方向一致 |
| D005 | GitHub 为第一垂直场景，X 接入后置 | 建议基线 |
| D006 | 先个人真实闭环，再群体发现 | 建议基线 |
| D007 | Python/FastAPI + Next.js + SQLite，本地优先 | 建议基线 |
| D008 | 用户数据默认私有，明确共享权限及来源区分 | 建议基线/安全要求 |
| D009 | 参考 Karakeep，不直接复制 AGPL 业务代码 | 建议基线 |
| D010 | 基础开源 + 商业云端或专业服务 | 待验证与许可证确认 |
| D011 | $30/月基础设施上限、7 日/90 日开发目标 | 建议目标，尚未批准或实测 |
| D012 | 早期发现、信誉算法、推广、Marketplace | 后续假设，不进 Phase 1 |

## 17. 现在立即执行什么

**首个任务：Phase 0 — Genesis。**

将本文档保存至 `UniLike/docs/UNILIKE_SESSION_CONTEXT.md`，让 Codex 阅读它、初始化项目、复核开源参考、生成可执行任务及接口契约。Founder Review 后开始第一条真实链路。Cursor 在核心 API 契约稳定后介入。

首个可展示的产品成果不是一张精美首页，而是：真实 GitHub Star 成功导入 → 用户补充认可维度 → 关系持久化 → AI 通过 MCP 查询到真实记录 → 另一个 AI 或 Web 能读取同一记录。随后才验证发现新项目的能力。

---

## 附录 A. 事实核验入口

以下为开发时应优先使用的官方资料入口。本文件是对讨论的整理，不是本轮重新进行的实时网页/源码审计；链接、功能、许可证、价格与客户端支持需按实际版本核验。

- Karakeep: <https://karakeep.com/> / <https://github.com/karakeep-app/karakeep>
- GitHub REST Starring: <https://docs.github.com/en/rest/activity/starring>
- GitHub API rate limits: <https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api>
- GitHub Terms: <https://docs.github.com/en/site-policy/github-terms/github-terms-of-service>
- MCP specification: <https://modelcontextprotocol.io/>
- MCP Python SDK: <https://github.com/modelcontextprotocol/python-sdk>
- Codex: <https://developers.openai.com/codex/>
- Nostr NIPs: <https://github.com/nostr-protocol/nips>
- X developer documentation: <https://docs.x.com/>

## 附录 B. 本次整理的边界

本文保留创始讨论中的核心设计、取舍、商业假设和执行路径，合并重复内容，删除无意义的模拟分数和重复 UI 原型。对单用户冷启动、数据授权、来源区分、历史 Star 热度、开源许可与 MCP 非排他性作了明确补充。没有实际创建 UniLike 仓库、运行代码、核查当前第三方实时定价或重新审计参考仓库。最终技术与商业决策以 Founder 的批准和真实验证为准。

**Endorse Everything. Discover What Matters. Give AI Access to Human Judgment.**
