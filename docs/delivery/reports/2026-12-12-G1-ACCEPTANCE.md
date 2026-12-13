# 2026-12-12 · G1 验收实测

- 执行者：Cursor
- 分支：`p1-06-web`
- 命令入口：`uv run python scripts/acceptance_g1.py`
- 明细 JSON：[g1-acceptance-latest.json](g1-acceptance-latest.json)（脱敏计数，无仓库名/无 token）

## 场景结论

| 场景 | 状态 | 证据摘要 |
| --- | --- | --- |
| A1 真实 GitHub 导入 | **通过** | 本机 `gh auth token` → `UNILIKE_GITHUB_TOKEN`；首次 `succeeded` seen=29 created=27 skipped=2；二次导入 unchanged=27 created=0；active `native_star`=27 |
| A2 Web 认可重放 | **通过** | 同幂等键 replayed=true；含大小写/端口/query/fragment URL |
| A3 搜索与游标 | **通过** | search 200；坏游标 400；不存在详情 404 |
| A4 profile-v1 | **通过** | algorithm_version=profile-v1；sample_count=27 |
| A5 MCP | **通过（协议）** / **部分（Codex CLI 会话）** | 官方 SDK/runtime：五工具路径、APPROVAL_REQUIRED→批准写入、重启同 ID。Codex：`codex.exe` 0.167.0-alpha.4.1 已探测；`codex mcp add unilike-g1` 成功；`codex exec` 因 ChatGPT 账户模型策略/网络超时未能完成会话内 tools/call（非 UniLike 服务端故障）。探针后已 `mcp remove` |
| A6 导出清理 | **通过** | export 无 credentials；revoke 200；clear 204。顺带修复 clear 时 `import_runs` FK 顺序与 Windows 文件锁重试 |

## 自动化回归

```text
uv run pytest -q  → 见本轮结果
```

## 修复

- `clear_owner_database`：先删 endorsements 再删 import_runs；unlink 短重试，仍锁定则 Busy。

## Founder

本包满足 G1 **可放行的技术证据**（A1 真导入 + A2–A6）。若要求 A5 必须在 Codex 会话内完成 tools/call，请切换可用模型/API 账户后重跑：

```powershell
$env:UNILIKE_GITHUB_TOKEN = (gh auth token)
uv run python scripts/acceptance_g1.py
# Codex：配置可用模型后 mcp add + exec 调用 unilike_*
```

**Cursor 不自行批准 G1**；请 Founder 确认后记入决策日志。
