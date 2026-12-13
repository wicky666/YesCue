# Windows 本地安装与运行（P1-07.03）

适用于干净目录复演。仅 loopback，无外部部署。

## 依赖

| 组件 | 版本线索 |
| --- | --- |
| Windows 10/11 | 已验证 |
| Python | 3.12+（仓库 `.python-version`） |
| [uv](https://github.com/astral-sh/uv) | 用于同步 Python 依赖 |
| Node.js | 20+ / 22（Web） |
| npm | 随 Node |
| 可选 | Google Chrome（Playwright `channel: chrome`） |

## 安装

```powershell
cd D:\Git_Workspace\UniLike
.\scripts\check-genesis.cmd
uv sync --frozen --extra dev
npm.cmd --prefix apps\web ci
```

复制 `.env.example` 为 `.env`（勿提交）。按需设置：

- `UNILIKE_DATABASE_PATH` — 默认项目 `.local\unilike.sqlite3`
- `UNILIKE_GITHUB_TOKEN` — 只读，仅导入进程
- `UNILIKE_MCP_TOKEN` — MCP 客户端密钥（来自 Web 签发，勿入库）

## 启动

终端 A（API，打印 pairing / confirm code）：

```powershell
uv run unilike-api
```

终端 B（Web，`127.0.0.1:3000`）：

```powershell
npm.cmd --prefix apps\web run dev
```

浏览器打开 `http://127.0.0.1:3000`，粘贴配对码。

MCP：`uv run unilike-mcp`，配置见 [MCP_LOCAL_CLIENT.md](MCP_LOCAL_CLIENT.md)。

## 升级

```powershell
uv sync --frozen --extra dev
uv run unilike-db upgrade
npm.cmd --prefix apps\web ci
npm.cmd --prefix apps\web run build
```

## 停止

结束 `unilike-api` / `unilike-mcp` / `next` 进程。无系统服务。

## 导出与卸载

- Web → Integrations → Export，或 `POST /v1/me/export`
- 清空：Integrations → Clear（需终端 confirm code）
- 卸载：删除仓库目录与 `.local` 数据；`Remove-Item -Recurse .venv, apps\web\node_modules`

## 已知限制

- P1 单机单用户；清空后需重启 API
- 真实 GitHub / 真实 Codex 缺凭据时保持待验收
- Playwright 默认使用本机 Chrome 通道，避免额外下载
