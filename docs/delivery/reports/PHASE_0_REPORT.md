# UniLike Project Genesis · 初始化评审报告

2026-12-12 · 面向 Founder 与 ChatGPT · Phase 0 已交付，G0 已批准

**评审后更新**　Founder 已批准 Cursor 开展本地 Phase 1 开发，见 D017。下文保留 Genesis 时点的建议和检查结果。当前接续点为 P1-01.01。

**建议批准本地个人闭环，按真实证据决定是否继续投入群体发现。** 首个演示要让 Founder 导入本人 GitHub Star，写下一条“值得研究”的理由，由 Codex 查询，再批准一条 Agent 代写，重启后从 Web 复核相同记录。这个演示同时检验独立判断、来源可追溯、用户授权和跨客户端复用。

## 1. 本轮交付

| 工作 | 产物与结论 |
| --- | --- |
| P0-01 初始化 | 在空目录建立本地 main 仓库，保留[创始纪要](../../UNILIKE_SESSION_CONTEXT.md)原始字节。建立 apps/api、apps/mcp、apps/web、core 四个领域目录、database/migrations、integrations/github 和 tests。目录用于交接，应用代码从 P1 开始 |
| P0-02 调研 | [11 个仓库的固定快照](../../evidence/OPEN_SOURCE_RESEARCH.md)，包括许可证据、代码路径、提交活动与借鉴限制 |
| P0-03 方案 | [愿景](../../intent/PRODUCT_VISION.md)、[PRD](../../requirements/PRD.md)、[架构](../../design/ARCHITECTURE.md)、[模型](../../design/DATA_MODEL.md)、[REST](../../design/API_SPEC.md)、[五工具 MCP](../../design/MCP_SPEC.md)、[决策日志](../../decisions/DECISIONS.md) |
| P0-04 执行 | [DOC 导航](../../README.md)、[角色](../../../AGENTS.md)、[Cursor 提示词](../../../START-HERE.md)、[路线图](../../../ROADMAP.md)、[WBS 索引](../../../TASKS.md)、[验收手册](../ACCEPTANCE.md)、[状态](PROJECT-STATUS.md) |

## 2. 产品和商业判断

被用户亲自补充的理由、实际使用结果和自愿共享的关系，可能让同一批公开项目产生更有用的排序。P1 先观察真实任务中是否再次使用这些判断。P2 在相同候选集合上盲评个人主题匹配与加入关系后的排序。授权覆盖、有效样本和失败案例都要报告。若结果无法改善，网络效应仍未得到验证。

建议以单一 Scout Pro 任务验证付费意愿，人工试点先核算实际交付成本，再决定托管与订阅。企业情报、赞助及市场留待独立验证。Stars、问卷、账面试算均不能证明真实支付。首单、退款、续费和贡献利润分开记录。

## 3. 技术和安全结论

- 采用本地 Python 共享用例、FastAPI 与官方 MCP SDK 两入口、SQLite 单库、Next.js 四页。读操作先按 owner 和授权过滤。P1 无共享、爬虫、X API 或付费模型依赖。初期新增基础设施支出目标接近零，云试验每月 30 美元仅为未批准提案。
- Star 只表明原生兴趣，真人与受指令 Agent 独立存储，AI 独立评价禁写。仓库按稳定 ID 去重，未知或冲突别名要求重新解析。部分同步不触发缺失撤回。授权、撤回、删除和导出均进入 G1 验收。
- Karakeep 的 STDIO、SDK 调用与游标可供参考，独立设计对象和认可语义。NIP-25/73/85 对反应、目标与声明的区分可借鉴。优先验证官方 MCP Python SDK 发行版。OpenRank 许可未确认，Brainstorm 自述 alpha，Trust Graph 只列为匹配方向的候选。快照抽查未覆盖完整依赖链。
- P1 信任本机操作系统账户。用户交给外部模型的数据副本、手动导出和磁盘物理残留有不同控制边界。远程访问、同步与共享需要额外隔离设计和用途授权。

## 4. 现场核验

| 项目 | 观察结果 |
| --- | --- |
| 本机 | Windows x64，NT 10.0.26300，PowerShell 7.6.9，Git 2.53.0.windows.1 |
| Python | python 与 py 系统别名在当前环境启动失败。uv 0.11.32，`uv python find 3.12 --offline --no-cache` 找到本机 CPython 3.12.13，实际导入 sqlite3 得到 3.53.1 |
| Web 与客户端 | Node 22.12.0、npm 10.9.0。可定位 Codex 与 Cursor 命令。具体前端版本、SDK 依赖解析和客户端兼容留在 P1 实测 |
| 原文 | 49,104 字节。SHA-256 为 `F4AC5B058D063212C57CE623AD91224247669C19ADD131CF81E61BE3C43546B9` |
| Git | 本地 main，未提交，无远程地址。忽略环境文件、密钥、个人库、导出、编辑器与本地工具缓存 |
| 交接静态检查 | 已通过。原文哈希、目录和 104 条本地链接有效。86 个 WBS 编号唯一，前置项均已定义且顺序有效，合计 420 人时。五工具 10 个合法样本通过，8 个非法样本被拒绝 |
| Cursor 自检兼容性 | 使用 Windows PowerShell 5.1 且 PATH 中没有 pwsh 的环境复测。CMD 入口自动定位 Codex 本地 PowerShell 7，完整自检退出码 0。另从 docs 子目录调用成功 |

```powershell
git status --short --branch
git remote -v
Get-FileHash docs/UNILIKE_SESSION_CONTEXT.md
uv python find 3.12 --offline --no-cache
.\scripts\check-genesis.cmd
```

真实 GitHub 导入、MCP 客户端对本产品读写、Web 构建、重启及权限回归均待 P1。调研访问的公开代码和静态样本不计产品使用证据。本轮未安装项目依赖、创建用户库、发布、部署或付费。

## 5. 交付预算与分工

共 86 个开发和验证子项。个人 MVP 38 项约 140 人时，授权发现 20 项约 102 人时。付费试点 6 项约 28 人时，托管订阅 16 项约 122 人时，灰度与商业评审 6 项约 28 人时。全部条件成立时合计 420 人时。估算未经过团队速度校准，另计招募、等待、留存、续订观察及返工。原七日目标作为演示检查点，90 天作为验证目标。

按 Founder 后续要求以 Cursor 单独实施为默认。Codex 可复核后端、模型与契约。每包结项记录实际命令、结果、变更、限制与下一编号。Founder 负责用户与商业活动和必要授权，ChatGPT 参与评审。首包为 [P1-01.01 至 P1-01.04](../wbs/01-LOCAL.md)。

## 6. 请评审的决策

| 议题 | 推荐默认值 | 代价或复核点 |
| --- | --- | --- |
| 首期范围 | 本人公开仓库的 Star 加手工 URL，暂不导入私有仓库 | 缩小覆盖，须显示排除项及未知仓库行为 |
| Agent 写入 | 独立凭据，写前本地 Web 逐笔确认，原参数重试 | 多一步操作，测完成率、授权失败与复用 |
| 部署 | 单机回环，两入口直连同一 SQLite | 同系统账户视为可信，需检查并发写和重启 |
| 节奏 | 以 A1–A6 为 G1 放行条件 | 原七日仅作演示目标，按首包回估 |
| 商业路径 | 先复用，再授权发现对照，再试付费 | 待确定样本、收益阈值、数据用途、成本与定价 |

G0 已批准本地开发。品牌、开源与商业许可、外部发布、试点共享、采购、云部署、收费及生产数据的决定单列。Cursor 使用[首次开发提示词](../../../START-HERE.md)接手。
