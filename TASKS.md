# 执行索引

2026-12-13 · D027 品牌迁移与 [VNext 评审包](docs/vnext/PRODUCT_STRATEGY_VNEXT.md) 已准备。[优化 WBS](docs/vnext/VNEXT_BACKLOG.md) 待 Founder 批准，未计入下表。

[当前接续点](docs/delivery/reports/PROJECT-STATUS.md) · [Cursor 指令](START-HERE.md) · [验收场景](docs/delivery/ACCEPTANCE.md)

| 区间 | 子项 | 初估人时 | 状态真源 |
| --- | ---: | ---: | --- |
| P1-01 至 P1-07 | 38 | 140 | [本地个人 MVP](docs/delivery/wbs/01-LOCAL.md) |
| P2-00 至 P2-04 | 23 | 120 | [授权发现](docs/delivery/wbs/02-DISCOVERY.md) |
| P3-01 | 6 | 28 | [付费试点](docs/delivery/wbs/03-COMMERCIAL.md) |
| P4-01 至 P4-02 | 16 | 122 | [托管和订阅](docs/delivery/wbs/03-COMMERCIAL.md) |
| P5-01 | 6 | 28 | [灰度和商业验收](docs/delivery/wbs/03-COMMERCIAL.md) |

完成状态只更新相应 WBS 行。执行前查[阶段门](ROADMAP.md)，真实凭据缺失可先做独立任务，禁止绕过依赖。每包输出文件、命令、版本、结果和阻塞。完整条件路径含追加的 P2-00，合计 438 人时，包含试验准备与分析，未计外部等待、返工或合规审查。

## Phase 0 交付

- [x] P0-01 创建本地仓库、纪要副本和工程目录，检查运行环境。
- [x] P0-02 核对开源项目、快照与许可证证据，标注未知。
- [x] P0-03 完成愿景、PRD、设计、契约、职责和决策提案。
- [x] P0-04 拆解 WBS，提供验收手册、交接提示词与静态自检。
- [x] G0 Founder 于 2026-12-12 明确批准 Cursor 本地 Phase 1 开发，见 D017。
- [x] P1-01 工程基线与契约（.01–.04）。证据见[基线报告](docs/delivery/reports/2026-12-12-P1-01-BASELINE.md)。
- [x] P1-02 持久化和关系规则（.01–.08）。证据见[持久化报告](docs/delivery/reports/2026-12-12-P1-02-PERSISTENCE.md)。
- [x] P1-03.01–.05 GitHub Star 导入 fixture 路径。证据见[导入报告](docs/delivery/reports/2026-12-12-P1-03-GITHUB-IMPORT.md)。
- [x] P1-03.06 真实 GitHub 导入（脱敏计数）。见[G1 验收](docs/delivery/reports/2026-12-12-G1-ACCEPTANCE.md)。
- [x] P1-04 REST 与画像（.01–.05）。证据见[REST 报告](docs/delivery/reports/2026-12-12-P1-04-REST-PROFILE.md)。
- [x] P1-05 MCP（.01–.03）。SDK/审批通过；Codex MCP 已注册，exec 受账户模型限制。
- [x] P1-06 Web（.01–.08）。证据见[Web 报告](docs/delivery/reports/2026-12-12-P1-06-WEB.md)。
- [x] P1-07 本地交付与 A1–A6 验收脚本。见[G1 验收](docs/delivery/reports/2026-12-12-G1-ACCEPTANCE.md)。
- [x] **G1 通过 · P2 放行（D019，2026-12-13 Founder 确认）。**
- [x] 2026-12-13 产品化对齐（D018）。见[报告](docs/delivery/reports/2026-12-13-PRODUCTIZATION.md)。
- [x] P2-00.01 个人 Discover（已知集过滤 + 主题基线 + REST/Web）。见[报告](docs/delivery/reports/2026-12-13-P2-00-PERSONAL-DISCOVER.md)。
- [x] P2-00.02 Discover v2 + MCP `yescue_discover`（30 天 / stars&lt;500 / indie / 商业研究）。见[报告](docs/delivery/reports/2026-12-13-P2-DISCOVER-V2-AGENT.md)。
- [x] P2-00.03 授权同伴协同过滤（Jaccard/Cosine，无 LLM）。见[报告](docs/delivery/reports/2026-12-13-P2-COLLABORATIVE-CF.md)。
- [x] D020 Modular Monolith 目标架构落档（非微服务；首版仅 GitHub Adapter）。见[架构](docs/design/ARCHITECTURE.md)。
- [x] D021 坚持 Python 后端 + TypeScript 前端（非全 TS）；理由见 ADR-04。
- [x] D022 概念数据模型与目标表目录查漏补缺（不建全表）。见[数据模型](docs/design/DATA_MODEL.md)。
- [x] D023 Event-Driven：状态表+业务事件（无 Kafka）；隐私删除优先。见 ADR-05 / [架构](docs/design/ARCHITECTURE.md)。
- [x] D024 四算法引擎 + 可解释推荐契约。见 ADR-06。
- [x] D025 MCP 商业服务边界（STDIO→HTTP/OAuth、scopes）。见 ADR-07 / [MCP_SPEC](docs/design/MCP_SPEC.md)。
- [x] D026 分层计算与 GitHub 成本控制。见 ADR-08。
- [x] 前后端/管理端连通自测（pytest + Playwright + connectivity_smoke）。见[报告](docs/delivery/reports/2026-12-13-CONNECTIVITY.md)。
- [x] Early Discovery 产品面：营销首页、兴趣仪表盘、价值图谱 `GET /v1/graph`。

### 前端记录的契约缺口

| 缺口 | 说明 | 归属 |
| --- | --- | --- |
| Discover API | P2-00.01–.03 已交付（个人 + 授权协同） | 已关闭 |
| Value Graph API | 仍未开工 | P2 后续 |
| 群体证据 | 真实多用户授权网络仍待 P2-02 | P2-02+ |
| Web Links 源 | URL 认可走 My Likes | 可选增强 |
| MCP peer 写入 | 同伴语料暂仅 REST/Web | 可选增强 |

[初始化报告](docs/delivery/reports/PHASE_0_REPORT.md)记录 P0-01 至 P0-04 的证据。
