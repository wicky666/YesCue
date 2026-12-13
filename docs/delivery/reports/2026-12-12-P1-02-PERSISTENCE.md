# 2026-12-12 · P1-02 · 持久化和关系规则

- 负责人：Cursor（单独交付）
- 分支：`p1-02-persistence`
- 已批准范围：D017，本地 Phase 1
- 关联验收：A2 / A6
- 状态：P1-02.01–P1-02.08 完成
- 预估 32 人时；本会话一次连续交付

## 变更摘要

| 子项 | 产物 |
| --- | --- |
| P1-02.01 | Alembic `20261212_0001`：identities / credentials / objects / object_aliases 与部分唯一索引 |
| P1-02.02 | `20261212_0002`：import_runs、endorsements、dimensions（六维种子）、values/history、write_requests、tombstones、app_meta |
| P1-02.03 | `unilike.identity`：bootstrap、凭据摘要、scope、跨主体拒绝 |
| P1-02.04 | `unilike.objects`：`github:repository:<id>`、别名开闭、改名与旧名复用不继承 |
| P1-02.05 | `normalize_http_url`：主机/默认端口归一，路径大小写与查询保留，拒绝凭据与敏感参数，零网络 |
| P1-02.06 | `EndorsementService`：创建/全量更新/同内容幂等/撤回/恢复；多来源共存；版本冲突 |
| P1-02.07 | `WriteRequestService`：5 分钟待批、改参冲突、批准后写入、过期清理、删除后 HMAC 墓碑 |
| P1-02.08 | 导出快照（无凭据/无待批）、删除级联、清空关连接并删除 sqlite/WAL/SHM |

CLI：`uv run unilike-db upgrade|downgrade|bootstrap`

## 验证

| 验证层级 | 环境与版本 | 实际命令或操作 | 预期 | 实测和脱敏证据 | 结论 |
| --- | --- | --- | --- | --- | --- |
| 自动化 | Windows · CPython 3.12.13 · uv 0.11.32 | `uv run pytest -q` | 迁移、隔离、对象、认可、队列、导出删除通过 | **34 passed**（含既有 P1-01） | 通过 |
| 自动化 | 同上 | 临时库 upgrade→downgrade→upgrade | 版本戳提交，六维仍为 6 | alembic_version=`20261212_0002`；dimensions=6 | 通过 |
| 自动化 | 同上 | `.\scripts\check-genesis.cmd` | 静态检查通过 | Context/WBS/MCP OK | 通过 |
| 真实 GitHub | — | — | — | 未涉及（P1-03） | 不适用 |
| 真实 MCP | — | — | — | 业务写入仍待 P1-05 接线 | 不适用 |
| 用户 / 支付 | — | — | — | 未涉及 | 不适用 |

### 关键修复

- Alembic + SQLAlchemy 2：改用 `connectable.begin()`，否则 `alembic_version` 不提交导致假升级。
- Windows 清空库：先 `engine.dispose()` 再删文件，避免 WinError 32。

## 可复演

```powershell
cd D:\Git_Workspace\UniLike
git checkout p1-02-persistence
.\scripts\check-genesis.cmd
uv sync --frozen --extra dev
uv run pytest -q
$env:UNILIKE_DATABASE_PATH = "$env:TEMP\unilike-p102.sqlite3"
uv run unilike-db bootstrap
```

## 剩余风险

- 并发双写竞态仅覆盖唯一约束与版本检查路径，未做多进程压力。
- GitHub 导入批次状态机与真实 API 仍在 P1-03。
- MCP/REST 尚未挂载本领域服务（P1-04/P1-05）。

## 下一编号

**P1-03.01**（前置 P1-02.06 已满足）— `integrations/github` 只读客户端与账户预览。
