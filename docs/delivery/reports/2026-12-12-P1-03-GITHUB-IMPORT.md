# 2026-12-12 · P1-03 · 本人 Star 导入

- 负责人：Cursor（单独交付）
- 分支：`p1-03-github-import`
- 已批准范围：D017，本地 Phase 1
- 关联验收：A1
- 状态：P1-03.01–.05 完成；**P1-03.06 阻塞（缺真实凭据）**
- 预估 23 人时

## 变更摘要

| 子项 | 产物 |
| --- | --- |
| P1-03.01 | `unilike.github.client.GitHubClient`：Bearer、API 版本、账户预览、跨主机拒绝、用户切换拒绝 |
| P1-03.02 | `parse_starred_page`：`star+json`、白名单元数据、缺 `starred_at` 不伪造、两页 fixture |
| P1-03.03 | `StarImportService`：活动批次互斥、每页 commit、进度、取消、重启标 `interrupted` |
| P1-03.04 | FakeClock + Retry-After/reset、5xx 有界重试、权限 403 与限流 403 分流 |
| P1-03.05 | 全量成功后缺失复核：先确认公开可达再 star 检查；仅撤回 `native_star`；重 Star 复活 |
| P1-03.06 | 未执行真实导入：环境无 `UNILIKE_GITHUB_TOKEN` 且无 `.env` |

私有仓库记 `skipped`；native 关系维度为空、理由 null。

## 验证

| 验证层级 | 环境与版本 | 实际命令或操作 | 预期 | 实测和脱敏证据 | 结论 |
| --- | --- | --- | --- | --- | --- |
| 自动化 / fixture | CPython 3.12.13 · uv 0.11.32 | `uv run pytest -q` | 导入路径与回归通过 | **43 passed** | 通过 |
| 自动化 | 同上 | `.\scripts\check-genesis.cmd` | 静态检查 OK | 通过 | 通过 |
| 真实 GitHub | — | 检查 `.env` / `UNILIKE_GITHUB_TOKEN` | 本人只读导入 | **均未配置** | **阻塞** |
| 真实 MCP / 用户 / 支付 | — | — | — | 未涉及 | 不适用 |

### 解除 P1-03.06 阻塞（Founder 本机）

1. 创建 classic PAT 或 fine-grained token，只读 `read:user` + starring 读权限。  
2. 写入本机环境变量 `UNILIKE_GITHUB_TOKEN`（勿提交）。  
3. 临时库执行 bootstrap 后调用 `StarImportService` 跑两轮，在报告中追加脱敏计数。

## 可复演（fixture）

```powershell
cd D:\Git_Workspace\UniLike
git checkout p1-03-github-import
.\scripts\check-genesis.cmd
uv sync --frozen --extra dev
uv run pytest tests/test_github_import.py -q
```

## 剩余风险

- 真实限流与分页体积未经实测。  
- REST 路由尚未暴露导入 API（P1-04）。  
- P1-03.06 完成前 G1 的 A1 真机证据保持待验收。

## 下一编号

**P1-04.01**（前置 P1-02.08 已满足；与阻塞的 P1-03.06 独立）— `apps/api` 本地启动、配对、会话与 CSRF。
