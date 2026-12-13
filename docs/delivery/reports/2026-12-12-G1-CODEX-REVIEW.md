# UniLike G1 独立评审与 Cursor 修复清单

2026-12-12 · Codex 评审 · 供 Founder、ChatGPT 与 Cursor 使用

**建议保留 G0 对本地 Phase 1 的授权，暂缓 G1 放行。** 下一次演示应从已导入的真实仓库开始，在同一对象上补充判断、找回理由、批准代写、重启复查、撤回其中一条。当前 API 已能支撑其中多步，Web 和验收脚本还没有串起这条用户旅程。

## 一、依据和进度

本地分支 `p1-06-web` 尚无提交，`git remote` 为空。已检查关联 GitHub 可检索仓库，未确认同一项目的远端。评审采用工作区最新文件，包括评审期间新增的 [Cursor G1 报告](2026-12-12-G1-ACCEPTANCE.md)、[验收计数](g1-acceptance-latest.json)及更新后的[项目状态](PROJECT-STATUS.md)。复核前后 129 个工程及测试文件的路径与内容摘要一致。缺少提交哈希，建议修复前先排除个人数据、凭据和本机探针原始日志，再建立本地基线提交，修复与复测分别关联提交。

[WBS](../wbs/01-LOCAL.md) 的 38 个 P1 子项均已勾选，[状态页](PROJECT-STATUS.md)写 37/86，并把 A1–A6 汇总为通过。当前可确认的证据如下。标准以 [PRD](../../requirements/PRD.md)、[验收手册](../ACCEPTANCE.md)和 [MCP 契约](../../design/MCP_SPEC.md)为准。

| 场景 | 已有证据 | 评审判断 |
| --- | --- | --- |
| A1 导入 | Cursor 记录两次真实导入，首次见 29、新增 27、跳过 2，复导新增 0、未变 27 | 服务层复导有证据。运行中进度、取消、手动再次同步尚需验证 |
| A2 主动认可 | 隔离复测按导入仓库 ID 新增多维认可成功，同一仓库画像仍计 1 | Web 缺直接入口，编辑出错，部分可选值写入失败 |
| A3 检索 | 有一般搜索与游标测试 | UTC 时间筛选实测 500，页面还缺维度和时间组合筛选 |
| A4 画像 | Cursor 实测 27 个样本，按对象去重逻辑成立 | 页面显示散列 ID，缺从具体主题到对应项目和理由的回查 |
| A5 Agent | 官方 SDK 的 STDIO 测试和进程内 runtime 有覆盖，Codex 注册及调用尝试有记录 | 真实 Codex 会话没有完成五工具调用，审批边界仍需修正 |
| A6 数据控制 | Cursor 的 API 导出、撤回、清空脚本记录成功 | Web 代理处理 204 时抛错，操作结果可能与界面反馈相反，清空的文件占用场景待复验 |

## 二、优先修复，按顺序交给 Cursor

### R1 · A2 同一项目保留多种来源

**实测阻塞**。导入条目详情仅提供查看和删除。把相同 GitHub 仓库根 URL 粘贴到新增表单，API 返回 422 OBJECT_UNRESOLVED。改用已导入 object_id 返回 200。已有认可的详情编辑同时发送 object_id 与 url，复测 422 INVALID_ARGUMENT，只发 ID 成功。Web 还提供 inspiring、reliable、fun，三个值分别复测均返回 500。默认 worth_studying 会给未明确选择的用户附加研究意图。

- 在原生 Star 详情提供“添加我的认可”，以 object_id 新建 human_direct。已有真人记录时定位并编辑该记录。保留原生记录及原始时间。
- 新建、编辑共用六维契约，默认 general，支持多选，改理由时保留所有已选维度。服务端在提交事务前校验枚举与目标，错误返回结构化 4xx。
- 复验同一仓库原生、真人和受托三来源并存、分别撤回，计数按对象去重。验证从列表到详情再到 MCP 均可见同一条理由。

位置为 [My Likes](../../../apps/web/src/app/likes/page.tsx) 21、63、143 行，[详情](../../../apps/web/src/app/likes/[id]/page.tsx) 32、50、140 行，[客户端](../../../apps/web/src/lib/client.ts) 77–82 行，[对象解析](../../../src/unilike/objects/service.py) 96 行及 [关系服务](../../../src/unilike/endorsements/lifecycle.py) 427 行。

### R2 · A6 删除、清空与撤权的真实结果

**实测阻塞**。使用本地已安装 Next.js 加载实际代理 DELETE 处理器，模拟上游成功返回 204。传入空 ArrayBuffer 时构造响应抛出 Invalid response status code 204，传入 null 返回 204。后端可能已经完成删除，用户却看到错误。另据静态检查，清空先提交删除，随后遇文件占用可返回 BUSY。路由设置删除 Cookie 后又新建返回对象，原响应头可能丢失。

- 无正文状态转发 null 并保留 Set-Cookie。清空前先确认独占条件，区分“尚未执行”和“逻辑清空已完成但文件清理待处理”。明确重启、会话失效和重新配对行为。
- 只用临时库，经浏览器代理实测删除一条、注销、撤销客户端、清空及 MCP 占用文件，检查响应、复查结果和重启后一致性。

位置为 [Web 代理](../../../apps/web/src/app/v1/[...path]/route.ts) 57 行、[清空路由](../../../src/unilike/api/routes/me.py) 40 行及 [清空事务](../../../src/unilike/endorsements/lifecycle.py) 357 行。

### R3 · A2/A6 并发一致性

**实测阻塞**。两轮全量 pytest 均为 54 通过、1 失败。单独重复同一并发用例 6 次，4 次通过、2 次失败。错误为 `UNIQUE constraint failed: objects.canonical_key`。同 URL 查无对象后并发插入，失败请求未转换成业务冲突。

- 对象创建用唯一键冲突可恢复的写入并重读，版本更新使用原子条件。对象、关系、历史和请求结果在同一业务事务内保证一致，避免笼统吞掉数据库异常。
- 保留现有用例，增加同步起跑、同键重放、不同键同目标、并发更新。建议连续 20 轮，首次同目标不同键的版本 0 创建恰好一次成功，其他均为受控冲突，只有一条对象、关系与创建历史。

位置为 [并发回归](../../../tests/test_p1_07_resilience.py) 42 行、[对象登记](../../../src/unilike/objects/service.py) 103–120 行。

### R4 · A5 代写权限与确认

**代码审查，待隔离回归**。写请求的数据库键包含 writer，审批路由却仅按 owner、operation 和 key 取第一条。批准后重试分支没有复核到期时间，拒绝或过期同键会再建待批。更新受托关系时按 owner、object、source 找旧行，缺少原 writer 检查且会覆盖 writer_id。审批页的 before 恒为空。

- 独立唯一审批 ID 绑定客户端、目标、版本和请求内容。在最终事务复核当前凭据、作用域、归属、时效和摘要，原子消费批准。拒绝或到期为终态，重新发起要求新键。审批页面展示可辨认的对象名、客户端和变更前后内容。
- 用两个临时客户端验证同键各自归属、拒绝、到期、审批后撤权、版本变化、重复消费和仅修改自己受托记录。所有失败路径不得新增或覆盖业务关系。

位置为 [审批路由](../../../src/unilike/api/routes/approvals.py) 58、76 行、[审批队列](../../../src/unilike/endorsements/queue.py) 75–95 行、[关系更新](../../../src/unilike/endorsements/lifecycle.py) 470–517 行。

### R5 · A1 导入的进度、取消和重新同步

**代码审查与接口观察**。POST 等到 svc.run 结束才返回 202，隔离导入拿到的首个状态已经是 succeeded。Web 等待时禁用取消，返回后仅查询一次。成功后同一账户的幂等键未重置，下一次点击可能返回旧批次。默认启动还会把所有活动批次标为 interrupted，现有互斥用例显式关闭了这一默认行为。

- 先提交 queued 并返回 run_id，由现有单进程后台任务独立会话运行。Web 轮询到终态，恢复活动批次，运行中可取消。传输重试复用原键，用户主动重新同步用新键。仅启动恢复时处理已失去执行者的批次。
- 用延迟两页数据从真实 Web 验证进度和取消，第二个独立请求不得抢占运行批次。取消、部分失败、重复页或覆盖不明均禁止批量推断缺失。导入后使过期列表游标失效。

位置为 [导入路由](../../../src/unilike/api/routes/github_import.py) 68–86 行、[批次服务](../../../src/unilike/github/import_service.py) 67、408 行、[导入页](../../../apps/web/src/app/integrations/page.tsx) 43、135 行、[幂等键管理](../../../apps/web/src/lib/idempotency.ts) 4 行。

### R6 · A3/A4 从兴趣回到理由

**实测阻塞**。同一临时库使用带 Z 的 UTC 时间分别传 from 与 to，搜索均为 500，画像均为 200。SQLite 读出的行为时间在接口上缺时区，搜索直接比较日期，画像已使用 ensure_utc。页面还缺时间与维度筛选，画像汇总后只显示一组 UUID。

- 统一 UTC 解析、序列化和半开区间校验。对同一仓库做 REST/MCP 对照，覆盖上下边界、空时间、非零时区和非法区间。UI 补齐来源、时间、维度筛选及可见性。
- 每个画像主题和语言直接显示可回查项目。点击后在同一范围内查看本人认可理由和时间。验收问题为“上个月我为什么认为这个项目值得研究，后来是否标过实际使用？”

位置为 [搜索](../../../src/unilike/endorsements/query.py) 77 行、[画像计算](../../../src/unilike/profile/service.py) 43 行、[日期序列化](../../../src/unilike/api/serializers.py) 26 行及 [画像页面](../../../apps/web/src/app/profile/page.tsx) 130 行。

### R7 · G1 证据与复验

**验收缺口**。[现有验收脚本](../../../scripts/acceptance_g1.py) 93 行的 A1 判断未检验第二批结果。A2 走普通 URL，A5 直接调用 runtime 函数，并通过数据库服务批准，未跨真实 Codex 和浏览器。新建 runtime 验证同 ID 仅覆盖进程内路径。现有 Codex 探针日志记录网络超时和模型不可用，缺少成功调用结果。[Web 冒烟测试](../../../apps/web/e2e/smoke.spec.ts) 覆盖配对、新建 URL 和基本导航，未覆盖前述主旅程。

- 先将 P1-05.03、P1-07.01 标为待验收，P1-07.02 标为回归失败，按 R1–R6 复核 P1-06 对应子项。同步 WBS、TASKS、PROJECT-STATUS 和 G1 报告。脚本分别输出 fixture、API、STDIO、浏览器、真实 Codex 和真实 GitHub 结果。缺项为 blocked，禁止合并成全绿。
- 真实复验只用获授权的本人数据。用同一仓库连续完成导入与复导、Web 补维度及理由、真实 Codex search/get/get_profile、拒绝一次、新键批准 endorse、同键重放、重启 API/Web/MCP 后复查、批准 revoke、撤销客户端。确认真人理由与原生 Star 均保留。记录脱敏代号、时间、进程、版本、结果及失败原因。
- 只在可丢弃的独立库验证清空和异常恢复。G1 证据齐全后提交 Founder 与 ChatGPT 复核。试点、群体推荐、支付保持后续阶段。

## 三、复核记录

| 操作 | 本轮结果 |
| --- | --- |
| `git status --short --branch`、`git remote` | 无提交、无远端，工作区源码未跟踪 |
| `.\scripts\check-genesis.cmd` | 通过。仅为目录、链接、WBS 和 Schema 样本检查 |
| `npm.cmd --prefix apps/web run typecheck` | 通过。未运行本轮生产构建和浏览器全套测试 |
| `.\.venv\Scripts\python.exe -m pytest -q --tb=line` | 两轮全量结果一致，54 通过、1 失败。首轮使用 --tb=short |
| `.\.venv\Scripts\python.exe -m pytest -q tests/test_p1_07_resilience.py::test_concurrent_human_endorse_same_url --tb=line` | 6 次独立执行中 2 次失败 |
| FastAPI TestClient、FixtureTransport、临时 SQLite，按 Web 请求体及对照输入调用 | R1、R5、R6 结果。未访问真实个人库 |
| 已安装 Next.js 与项目代理处理器，模拟无正文 204 | R2 复现，空正文对照返回 204 |

本轮仅新增本评审文档。真实 GitHub 数字来自 Cursor 的脱敏产物，本轮没有重新获取个人凭据或运行真实导入。真实 Codex 调用、后续用户复用和发现质量仍待证据。

## 四、可直接交给 Cursor 的指令

```text
继续 UniLike 本地 Phase 1。先读 docs/delivery/reports/2026-12-12-G1-CODEX-REVIEW.md、AGENTS.md 和当前 WBS。按 R7 先修正验收状态，逐项复现 R1–R6，先补能捕获问题的回归用例，再修实现。优先完成同一仓库从 Star 到真人多维认可的 Web 入口，处理删除反馈、并发、授权、同步与时间筛选。逐项记录实际命令、证据和剩余问题。完成 R7 真实复验，缺凭据或客户端能力时单列阻塞并继续独立项。只提交 G1 复审，不进入 P2，不外发、不付费。保留其他人的改动。
```
