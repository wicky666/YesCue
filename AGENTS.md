# UniLike 协作约定

2026-12-12 Founder 已批准 G0，授权 Cursor 开展本地 Phase 1 开发，见决策 D017。2026-12-13 D018 确认 Open Core 与商业方向（非实现授权）。按 PROJECT-STATUS 与 P1 WBS 接续，完成 G1 验收后提交评审。历史报告和示例提示词只作背景。产品对外叙事见 README 与 `docs/intent/COMMERCIAL.md`。

## Cursor 单独交付模式

按最新要求，Founder 只需给 Cursor 下达[执行指令](START-HERE.md)。下表描述常规分工。单独交付时 Cursor 依次承担每个 WBS 的实施、测试和回写，包括原属 Codex 的后端任务。Codex 作为可选评审者，交接时显式改派，禁止重复写入。同一契约的变更先更新设计再实现，前端继续通过类型化接口访问。商业授权、真实访谈与支付证据由 Founder 或实际参与者提供。

## 领取任务

1. 通读[创始纪要](docs/UNILIKE_SESSION_CONTEXT.md)，再看[决策日志](docs/decisions/DECISIONS.md)、[PRD](docs/requirements/PRD.md)、[架构](docs/design/ARCHITECTURE.md)、[数据模型](docs/design/DATA_MODEL.md)、[REST](docs/design/API_SPEC.md)、[MCP](docs/design/MCP_SPEC.md) 和[任务表](TASKS.md)。以 Founder 最新明确决策为准，变更记入日志并同步受影响的契约与验收。
2. 先检查 `git status --short --branch`。每项任务只有一名负责人，优先用独立分支。协调 WBS 的编辑顺序，保留他人的改动。接口差异先写出最小请求、预期响应与兼容影响，再由契约负责人修订。
3. 完成时更新任务状态、实际文件、执行命令、结果、未验证项和下一步。按 fixture、真实服务、真实用户证据分别记录，失败或受阻保留原因。设计文档中文为主，公开 README、代码与标识符用英文。

| 角色 | 决策和写入边界 |
| --- | --- |
| Founder | 方向、范围、体验、用户招募、商业试验和最终放行。单独授权许可证、对外发布、部署、支出 |
| ChatGPT | 评审需求、架构、验收与风险，意见由 Founder 确认后落档 |
| Codex | `core/`、`database/`、`integrations/github/`、`apps/api/`、`apps/mcp/`、`tests/`、契约与迁移。负责权限、算法和服务端验收 |
| Cursor | 契约稳定后负责 `apps/web/` 内 Next.js、类型化客户端、交互、Playwright。缺字段在任务表交给当前契约负责人，业务规则、来源判定和数据库由服务端统一处理 |

## 每次变更都要守住的边界

- 核心对象是有来源、理由、时间与权限的认可关系。导入、真人操作、受指令 Agent 和 AI 独立评价分开。禁止合成真人数据或群体背书。
- 默认私有，服务端解析主体。读、写、计数、导出与证据查询都检查权限。测试使用隔离临时库。真实验收仅用本人授权数据，报告只记脱敏结果。
- Token、密钥、真实数据库、导出、请求正文与个人内容禁止提交。只在本机回环运行，STDIO 的 stdout 仅用于协议。无外部部署、自动推送或付费操作授权。
- 本地小团队成本优先。禁止引入付费推理、X API、批量采集、网页归档或提前搭建图基础设施。参考项目独立研究，禁止搬入第三方业务代码。
- Phase 1 合并检查按[任务表](TASKS.md)执行。涉及契约时同步 JSON Schema、接口样例、权限与两端回归用例。真实 GitHub 与真实 MCP 任一缺失，闭环保持待验收。
