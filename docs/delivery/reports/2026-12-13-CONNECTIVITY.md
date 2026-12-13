# 2026-12-13 · 前后端 / 管理端连通验收

本仓库无独立 Admin SPA；**管理端**指 Web 壳内 MCP 客户端与审批、Integrations（GitHub / 导出）。

## 结果

| 检查 | 结果 |
| --- | --- |
| `uv run pytest -q` | 62 passed |
| `npm --prefix apps/web run typecheck` | 通过 |
| Playwright `e2e/smoke.spec.ts` | 通过：配对 → Likes → Profile → Integrations → MCP 客户端/审批 → Discover 同伴 → 回 Likes |
| `scripts/connectivity_smoke.py`（经 Web 同源代理） | `CONNECTIVITY_SMOKE_OK`：endorse、profile、discover、peers、CF 推荐 project-e、MCP client、approvals、export |

## 覆盖路径

- 用户端：My Likes / Discover / My Profile  
- 管理端：MCP Server（创建客户端、审批列表）、Integrations（页面可达；真实 GitHub 导入仍依赖 Token）  
- 代理：`apps/web` `/v1/*` → API `127.0.0.1:8765`

## 命令

```text
uv run pytest -q
npm --prefix apps/web run test:e2e -- --project=chromium
# API via scripts/e2e_api.py + web dev 后：
uv run python scripts/connectivity_smoke.py
```
