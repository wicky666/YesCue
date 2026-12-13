# 本地 MCP 客户端配置（P1-05）

STDIO 由客户端启动 UniLike，**stdout 仅承载协议**。凭据通过环境变量注入，禁止写入聊天或提交到 Git。

## 1. 准备数据库与 Web 配对

```powershell
cd D:\Git_Workspace\UniLike
uv sync --frozen --extra dev
$env:UNILIKE_DATABASE_PATH = "$PWD\.local\unilike.sqlite3"
uv run unilike-db bootstrap
uv run unilike-api
```

在另一终端用控制台打印的 pairing code 调用 `POST /v1/session`，再 `POST /v1/clients`（`request_write: true`, `confirmed: true`）取得一次性 `secret`。

## 2. Codex / 通用 STDIO 配置示例

将 `secret` 设为环境变量 `UNILIKE_MCP_TOKEN`（勿提交）。示例 `mcp.json` 片段：

```json
{
  "mcpServers": {
    "unilike": {
      "command": "uv",
      "args": ["run", "--directory", "D:/Git_Workspace/UniLike", "unilike-mcp"],
      "env": {
        "UNILIKE_DATABASE_PATH": "D:/Git_Workspace/UniLike/.local/unilike.sqlite3",
        "UNILIKE_MCP_TOKEN": "<paste-client-secret-once>"
      }
    }
  }
}
```

等价命令：`uv run unilike-mcp`（工作目录为仓库根）。

## 3. 工具与审批

| 工具 | 说明 |
| --- | --- |
| `unilike_get` / `unilike_search` / `unilike_get_profile` / `unilike_discover` | 需 `read` |
| `unilike_endorse` / `unilike_revoke` | 需 `request_write`；首次返回 `APPROVAL_REQUIRED` |
| 批准 | Web `GET /v1/approvals` → `POST /v1/approvals/{operation}:{key}` → 用**相同参数**重试工具 |

撤权：`DELETE /v1/clients/{id}` 后旧 token 立即 `UNAUTHENTICATED`。

## 4. 真实 Codex 验收

本机若已安装 Codex CLI 且完成上述配对，按顺序调用读写工具，并将 `unilike_discover`（近 30 天 / stars&lt;500）脱敏结果记入阶段报告。若 Codex 不可用，保留官方 Python SDK STDIO 探针证据，该项保持待验收。
