# A · 技术复核与更名迁移

保留 Python 应用服务、SQLite、Next.js、REST 与 STDIO 共用的模块化单体。当前短板集中在边界转换和界面契约。[架构](../design/ARCHITECTURE.md) · [模型](../design/DATA_MODEL.md) · [API](../design/API_SPEC.md) · [MCP](../design/MCP_SPEC.md) · [执行日志](evidence/runs.json)

## 按影响排序

| 等级 | 证据和影响 | 最小改动与回归 |
|---|---|---|
| P0 信任 | [发现页 L24–45、L123](../../apps/web/src/app/discover/page.tsx#L24)预填对象、同伴名、授权文本并固定 consent_confirmed。18 实际生成 User B 的推荐。[同伴路由](../../src/yescue/api/routes/peers.py)接收对象和声明，不能证明本人授权。图谱 [L125、136](../../src/yescue/graph/service.py#L125)统一使用 endorses | 实库默认禁用试验写入和协同消费。已存在语料标为待复核并排除，禁止仅凭名字删除。Web、MCP、图谱、计数和缓存走同一个有效授权判断。图谱区分 Star、本人和受指令关系，无可靠来源不画为真人 |
| P0 核心失败 | [前端 L76–105](../../apps/web/src/app/discover/page.tsx#L76)交 URL、建议维度和系统解释，[对象服务 L98](../../src/yescue/objects/service.py#L98)拒绝仓库根地址。06 与 20 都失败。若只放开 URL，可能产生重复对象，还可能把系统推断写成真人理由 | 保留稳定 ID 约束，走下文核验契约。前端只传明确选择，不代写商业判断或理由。已导入对象走本人可见的 object_id。测试改名、重复请求、撤销与跨来源共存 |
| P0 首次失败 | [API 包装 L77](../../apps/web/src/lib/api.ts#L77)对上游 401 也清 CSRF 并派发全局事件。03 回到配对页 | 会话错误使用独立机器码。凭据缺失/失效显示 GitHub 局部修复，其他响应不清本地会话。保留正常过期测试 |
| P0 复导 | [导入页](../../apps/web/src/app/integrations/page.tsx#L48)成功后未重置同账号 actionKey。[服务端 L68](../../src/yescue/api/routes/github_import.py#L68)命中已有任务即返回，14b 验证同 run。202 在 svc.run 后才返回，浏览器默认 30 秒超时，首次无法及时拿 run_id | 区分网络重试和新同步。先提交任务，再让单进程本地执行并以短事务记录进度。重启识别中断，有真实任务才启用取消。先不引入队列服务 |
| P0 解释 | [REST](../../src/yescue/api/routes/discover.py#L38)与 [MCP](../../src/yescue/mcp/runtime.py#L164)有同伴即切换。协同只用 limit 和 min_similarity。界面仍显示商业和天数选项。[加权汇总](../../src/yescue/graph/collaborative.py#L89)可高于 1 | 统一解析模式，返回有效筛选及忽略原因。去掉 ×100 标尺。未知和星数边界需 REST、MCP、查询与重排一致。用 19 的小数案例回归 |
| P0 审批 | [页面 L22、L177](../../apps/web/src/app/mcp/page.tsx#L22)默认申请写权限并显示 JSON。[审批列表](../../src/yescue/api/routes/approvals.py#L58)的 before 固定为空，决定时按 owner、operation、key 查首行，未用 writer 区分 | 默认只读，待批用唯一请求 ID 绑定 owner、writer、操作、版本、内容摘要和到期；旧 ID 仅无歧义时可解析。两个客户端同键互不批准。未实证错误批准，列为待回归风险 |
| P0 数据生命周期 | [导出及清库](../../src/yescue/endorsements/lifecycle.py#L295)与 23 的字段未列同伴。清库依赖最后移除数据库文件，显式删除列表未见两张 peer 表。锁文件时存在残留风险 | 定义本人可导出的授权元数据，排除他人原文和凭据。清库先事务清派生、子表、授权、主表，失败不得宣称全清。Windows 文件占用与进程重启单测。尚未复现实库残留 |
| P0 依赖 | [Web 锁定 Next 15.1.0](../../apps/web/package.json)。[官方 2025-12-11 公告](https://nextjs.org/blog/security-update-2025-12-11)列该分支对应修复为 15.1.11，该历史版本不能当作当前安全目标 | 对外前复查[维护者公告](https://github.com/vercel/next.js/security/advisories)，选仍维护且覆盖适用修复的版本，同步 React 与锁文件，执行构建和端到端回归。仅回环，不声明已修复 |
| P1 性能 | [检索 L71、111](../../src/yescue/endorsements/query.py#L71)先全量加载再切页。[首页](../../apps/web/src/app/page.tsx#L24)同时取画像、图谱和发现，共同失败。多次计算与外部查询可能影响首屏 | 先测 500/5,000/20,000 条的查询数、CPU、内存及 p95，再下推分页，按修订号缓存，外部结果独立恢复。D026 的 ETag 在客户端仍待补，不能仅凭一页 304 推断其他页不变 |

## P0 最小接口提案，尚未生效

- 现有 `POST /v1/endorsements` 输入普通 URL 或对象 ID，返回版本和重放状态。对 GitHub 新候选，建议新增 `POST /v1/objects/resolve-github`，请求 `{"full_name":"fixture/probe","expected_repo_id":"9000"}`，从受限 GitHub 适配器或最近经验证的同一主体查询快照取稳定 ID。手贴根地址可省 expected_repo_id。禁止直接信任浏览器给出的 URL/ID 或同伴 JSON，禁止任意地址抓取。
- 成功 200 返回 `object_id`、`github_repo_id`、`full_name`、`verified_at`；无权限不泄漏目标存在性，身份变化 409、无法核验 422 给恢复动作。仅解析不能产生任何认可，处理失败不留下可计数的边或无主对象。前端一次点击内部串联核验和已有写接口，写入事务负责版本与事件，重复提交复用同一键。既有 REST/MCP 调用保持有效。
- 对 `GET /v1/discover` 和 `yescue_discover` 增加可选 effective_filters、ignored_filters、source_kind。Peer 不足时按授权退回个人或回顾。失败写入维持原样。变更先同步 [JSON Schema](../design/mcp-tools.json)、前端类型和历史样例，再做实现。MCP 写权限和逐条审批不变。P2 保留批处理接口和同意版本，P3 不引入图数据库、远程认证栈或推理服务。

## 复现与失败记录

1. 在根运行 `uv sync --locked --extra dev`、`.\.venv\Scripts\python.exe -m pytest -q --tb=line`、`npm.cmd --prefix apps/web run build`、`npm.cmd --prefix apps/web run typecheck`。基线 63 项通过，17.01 秒。品牌改名后 63 项通过，18.36 秒，两次构建与类型检查均通过。
2. Web 3317 代理本机 API 18765，两个独立临时库，浏览器只准访问本机 Web。空库走 01→02→04–10→03。第二库由测试传输提供五页，每页 100，ID 1、2、1003 至 1500，项目均为公开模拟，主题 mcp、python，语言 Python。导入后再点一次，然后检索 repo-1499。18 沿用默认例子，19 加入 1003–1062 和未知 9000。20 点首条。导出只核对键名。
3. 初次运行先测 401，后续填写超时，调整到最后并确认回到配对。另一次 Web 批准后等按钮隐藏 6 秒超时，后两次记录 750 ms 后按钮数为 0，STDIO 复用同一键返回一次创建一次重放，根因未定位。两库切换的健康探测出现短暂连接拒绝，服务就绪后通过。未经真实外部助手对话验证。
4. [更名后实拍](evidence/yescue.png)与[复测记录](evidence/renamed.json)显示协议工具已更新，401、422、同 run 依旧。历史图像保留原貌，基线索引及日志的项目标识按 D027 统一，哈希、耗时和状态码对应原始版本。算法复算命令及数据见[发现评估](DISCOVERY_EVALUATION.md)。

## D027 迁移说明

GitHub 现为 [wicky666/YesCue](https://github.com/wicky666/YesCue)，原仓库 ID 1494622371。分支 `codex/yescue-brand`。历史 Git 对象与 MIT 未改。纪要仅替换品牌，校验值为 `AF5AC0E9439C3C3ADB6ED94E57DE88487C498C9023704FD47A593C9EFBFC4182`。

- 新目录运行 `uv sync --locked --extra dev`。CLI 为 `yescue-api`、`yescue-db`、`yescue-mcp`。所有环境变量使用 `YESCUE_` 前缀。MCP 六工具更新至 `yescue_*`，外部客户端需重新加载工具和配置。浏览器会话与语言键改名后需重新配对。导出格式标识为 `yescue-export-v1`，旧消费者需同步识别。
- 本机项目默认目录没有发现旧默认库。自定义库不做猜测、改写或重命名。升级前关闭服务并对已有数据库做一致性备份，使用 `YESCUE_DATABASE_PATH` 指向已有文件，先在副本上核对来源数量、版本与撤销。没有读取私人库或验证用户外部配置。本次不改变 SQLite 表结构。
- 用本轮更名前的隔离模拟库执行 SQLite 备份，在副本上加载更名后的 API，前后均为 500 条 native_star，完整性检查为 ok。此项不覆盖外部真实库。原仓库 Playwright 测试在更名后通过 1 项。创始自检原先无法识别 D019 且汇总漏算 P2-00 三项，已按决策与行数修正，结果为 89 个任务、438 人时。未追加功能授权。
