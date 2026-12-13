# 2026-12-12 · P1-04 · REST 与画像

- 负责人：Cursor（单独交付）
- 分支：`p1-04-rest-profile`
- 已批准范围：D017，本地 Phase 1
- 关联验收：A1–A6（API 层）
- 状态：P1-04.01–P1-04.05 完成
- 预估 20 人时

## 变更摘要

| 子项 | 产物 |
| --- | --- |
| P1-04.01 | `unilike.api`：`127.0.0.1` Host/Origin、一次性配对、HttpOnly 会话、CSRF、日志脱敏、`Cache-Control: no-store` |
| P1-04.02 | 详情/搜索、签名游标（绑定 owner+筛选+data_revision）、篡改游标 400 |
| P1-04.03 | `profile-v1`：字典样本 mcp=2/agent=1/Python=1/缺语言=1；撤 human 后样本仍 2 |
| P1-04.04 | 写入/撤回/删除、clients、approvals、github import（可注入 fixture client）、export |
| P1-04.05 | FastAPI `/openapi.json`；路径清单 [openapi-p1-04.paths.json](openapi-p1-04.paths.json)；前端可按 `/v1` 接入 |

启动：`uv run unilike-api`（控制台打印 pairing/confirm code）

## 验证

| 验证层级 | 环境与版本 | 实际命令或操作 | 预期 | 实测 | 结论 |
| --- | --- | --- | --- | --- | --- |
| 自动化 | CPython 3.12.13 | `uv run pytest -q` | API+既有回归 | **49 passed** | 通过 |
| 自动化 | 同上 | `GET /openapi.json` | 含会话/认可/画像/导入等 | 16 paths | 通过 |
| 真实 GitHub | — | 导入路由可用 fixture 客户端 | P1-03.06 仍阻塞 | 无 token | 阻塞保持 |
| 真实 MCP | — | — | P1-05 | 未测 | 不适用 |

### 前端接入标记

契约版本：`UniLike Local API` / 包版本 `0.1.0`。建议下一包 P1-06 用 OpenAPI 生成 TS 客户端；生成命令待前端脚手架后执行，例如 `npx openapi-typescript http://127.0.0.1:8765/openapi.json -o src/api/schema.ts`（需本机 API 已启动）。

## 可复演

```powershell
cd D:\Git_Workspace\UniLike
git checkout p1-04-rest-profile
.\scripts\check-genesis.cmd
uv sync --frozen --extra dev
uv run pytest -q
# 可选：uv run unilike-api
```

## 剩余风险

- `DELETE /me` 清空后需进程重启以重建库（P1 可接受）。
- 搜索在小规模下内存过滤；大数据量再下推 SQL。
- P1-03.06 / 真实 MCP 仍缺。

## 下一编号

**P1-05.01**（前置 P1-01.04 与 P1-04.05 已满足）— MCP 只读工具接入同库同授权。
