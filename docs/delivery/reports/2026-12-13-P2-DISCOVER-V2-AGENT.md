# 2026-12-13 · Discover v2 · Agent 产品查询

- 决策：D019 续
- 目标话术：近 30 天 · 兴趣匹配 · indie · stars&lt;500 · 商业化研究

## 交付

| 项 | 内容 |
| --- | --- |
| 算法 | `discover-personal-v2`：时间窗、max_stars、indie 启发式、商业研究标记 |
| MCP | 第 6 工具 `unilike_discover` |
| REST | `GET /v1/discover` 默认对齐上述过滤器 |
| Web | Discover 页可调天数 / Stars / indie / 商业研究 |
| 文档 | [AGENT_CAPABILITIES](../../intent/AGENT_CAPABILITIES.md) |

## 仍不可用（诚实缺口）

相似用户、价值共识、发现者排名、兴趣趋势、真实「独立开发者群体关注」——需授权共享网络。

## 验证

| 命令 | 结果 |
| --- | --- |
| `uv run pytest -q` | 60 passed |
| web typecheck / build | 通过 |
