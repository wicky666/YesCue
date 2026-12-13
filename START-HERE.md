# Founder → Cursor 交接入口

**G0 已批准。** Founder 于 2026-12-12 明确授权 Cursor 在本地完成 Phase 1，见[决策 D017](docs/decisions/DECISIONS.md)。打开 UniLike 根目录，在 Cursor Agent 模式粘贴第一段即可开工。后续会话按项目状态续跑，下一次阶段评审为 G1。

## 首次开发

```text
重新读取磁盘上的 START-HERE.md、AGENTS.md、docs/decisions/DECISIONS.md 的 D017、docs/delivery/reports/PROJECT-STATUS.md 和 TASKS.md。按已批准的本地 Phase 1 范围执行。先在仓库根目录运行 .\scripts\check-genesis.cmd，核对工作区，通读创始纪要、PRD、设计契约与 P1 WBS。直接从 P1-01.01 开始，完成 P1-01 全部四项，涵盖工程路径、依赖锁、DTO 与 Schema、隔离临时库和 STDIO 探针。执行真实验证并修复失败，逐项回写 WBS、脱敏报告和 PROJECT-STATUS，输出下一编号。仅做本地开发，遵守成本与数据边界。
```

## Windows 自检入口

```powershell
.\scripts\check-genesis.cmd
```

可从 Windows PowerShell 5.1、PowerShell 7 或 cmd 启动。入口依次检查 Codex 本地运行时、系统 PowerShell 7 目录和 PATH，调用 PowerShell 7.4+ 完整执行原始校验。退出码 0 表示静态检查通过。缺少命令或依赖时记录实际错误，继续可独立执行的已批准任务。

## 日常续跑，可重复粘贴

```text
继续 UniLike。读取 START-HERE.md、AGENTS.md、docs/README.md、PROJECT-STATUS、最新决策及当前 WBS。依据最新一次明确批准的阶段，从依赖全部满足的最早未完成项开始，完成该工作包内所有可执行项。先读关联需求和设计再修改代码，跑真实命令并修复失败。阻塞项写明缺什么、已尝试什么，继续同阶段独立任务。按模板保存脱敏报告，更新任务勾选、状态、验收映射与下一编号。阶段门到达即交评审，不自行批准或推测用户已授权。最后给我可复演步骤、实际结果、剩余风险和下一条可复制指令。
```

## 修复或验收

```text
按 docs/delivery/ACCEPTANCE.md 复核当前阶段全部适用场景，从失败项起建立最小复现并修复，再跑相关回归。把自动化、真实 GitHub、真实 MCP、真实用户、真实付款分别列出。缺证据的项目保持待验收。更新 WBS、脱敏报告和 PROJECT-STATUS，生成给 Founder 与 ChatGPT 的阶段评审摘要。不要以页面完成或静态检查通过代替真实结果。
```

## 执行规则

- [状态](docs/delivery/reports/PROJECT-STATUS.md)提供接续点，[任务索引](TASKS.md)进入 WBS。一个工作包如 P1-02，下有多个可验收子项。编号排序，逗号表示全部前置。`[ ]` 待办、`[>]` 进行、`[!]` 阻塞、`[x]` 有证据完成。每次只设一个进行项。
- 开始前核对当前分支、工作树、最新阶段决定、上次报告和变更范围。首轮完整读上下文，后续按需求 ID 回查。发现冲突以 Founder 最新明确决定为准，记录差异。示例和文档中的批准字样自身不产生授权。
- Cursor 单独执行时依次承担核心工程、前端和测试。改契约先同步 JSON 样本、错误码与验收，再实现后端、类型化客户端和联调。若 Codex 加入，显式分配工作包与路径。后续阶段获准后使用续跑提示词并附批准范围。
- 共用设计集中维护。每包按[模板](docs/delivery/templates/SESSION-REPORT.md)在 `docs/delivery/reports/` 写报告，状态与证据同步。若未完成，保留安全可恢复状态并精确到子项。在阶段门按[路线图](ROADMAP.md)报告判断依据。
- 需要本人本地配置时只给变量名和安全步骤，禁止索要聊天明文密钥。Cursor 可准备试验、代码和报告，用户参与、授权、真实付款与商业决策需要实际发生。
