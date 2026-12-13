# 2026-12-13 · 产品化对齐与清理

- 负责人：Cursor
- 范围：文档叙事、Web 壳、垃圾清理；**不**实现付费、Discover 引擎或云托管
- 决策：D018

## 变更

| 类别 | 内容 |
| --- | --- |
| 产品文档 | README 改为对外三句定位；新增 `docs/intent/COMMERCIAL.md`；更新愿景与路线图商业节 |
| 决策 | D018 Open Core + 六产品假设 + 三大收入支柱 |
| Web | shadcn/ui + 深浅色；侧栏 Workspace/Sources/MCP；Discover / Value Graph / Web Links 标 Soon（无假数据） |
| 清理 | 删除根目录临时 SQLite、无关 `.sf` Salesforce 残留 |

## 未改

- 核心 Python 引擎、契约、迁移与 G1 证据保留  
- 不开工 P2 / P3 实现  
- 许可证与公开发布仍待 Founder  

## 验证

| 命令 | 结果 |
| --- | --- |
| `npm.cmd --prefix apps/web run typecheck` | 通过 |
| `npm.cmd --prefix apps/web run build` | 通过 |
| `npm.cmd --prefix apps/web run test:e2e` | 1 passed |
| `uv run pytest -q` | 55 passed |

清理：根目录 `.tmp-mcp-debug2.sqlite3*`、无关 `.sf/` 已删。G1 证据与交付报告保留。
