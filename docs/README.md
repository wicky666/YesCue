# YesCue DOC · 从上下文到交付

文档集中在 `docs/`。从[交接入口](../START-HERE.md)开始，按意图 → 需求 → 设计 → 决策 → 实现 → 交付 → 证据回查。根目录 README、AGENTS、ROADMAP、TASKS 提供项目入口与导航。

| 区域 | 唯一维护位置与用途 |
| --- | --- |
| 创始上下文 | [YESCUE_SESSION_CONTEXT](YESCUE_SESSION_CONTEXT.md) 仅按 D027 统一名称。原始字节见 Git 提交 d045368 |
| VNext | [Founder 评审页](vnext/PRODUCT_STRATEGY_VNEXT.md) · [产品走查](vnext/PRODUCT_AUDIT.md) · [执行计划](vnext/VNEXT_BACKLOG.md) · [离线原型](vnext/prototype/index.html) |
| intent | [产品愿景](intent/PRODUCT_VISION.md) · [商业 / Open Core](intent/COMMERCIAL.md) · [Agent 能力矩阵](intent/AGENT_CAPABILITIES.md) |
| requirements | [PRD](requirements/PRD.md) 管理 A1–A6、B1–B3，新增需求使用连续编号 |
| design | [架构](design/ARCHITECTURE.md) · [数据模型](design/DATA_MODEL.md) · [REST](design/API_SPEC.md) · [MCP](design/MCP_SPEC.md) · [Schema](design/mcp-tools.json) |
| decisions | [决策日志与 ADR](decisions/DECISIONS.md) 标识接受、提案、替代与日期 |
| delivery | [里程碑](../ROADMAP.md) · [任务索引](../TASKS.md) · [本地](delivery/wbs/01-LOCAL.md) · [发现](delivery/wbs/02-DISCOVERY.md) · [商业](delivery/wbs/03-COMMERCIAL.md) · [验收](delivery/ACCEPTANCE.md) |
| delivery/reports | [项目状态](delivery/reports/PROJECT-STATUS.md) · [Genesis 报告](delivery/reports/PHASE_0_REPORT.md) · [交接模板](delivery/templates/SESSION-REPORT.md) |
| evidence | [开源核验](evidence/OPEN_SOURCE_RESEARCH.md) 记录链接、版本、核验范围和缺口 |

## 后续上下文归档

每次有新增需求，先在 `requirements/REQ-序号-短名.md` 记日期、脱敏原意、目标用户、场景、范围、非目标、验收 ID 和待确认点。已存在的需求优先原处修订。跨模块取舍追加 ADR，写明受影响契约和历史替代关系。可独立交付的复杂功能在 `delivery/features/REQ-序号-短名/` 下按需放 README、方案、验收和引用，链接共用契约。避免多份 PRD 或任务状态并行维护。

每个新增任务沿用 WBS 编号，补依赖、工时、交付路径、验证方法、负责人例外。实现文件和迁移在工程目录。测试失败、回滚、复核结论入阶段报告。证据仅保留可分享摘要，真实数据库、日志原件、录屏与访谈原件留在受控位置。
