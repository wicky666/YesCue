# 2026-12-13 · P2-00.03 · 授权同伴协同过滤

- 决策：D019 续；产品图示「你 ↔ 用户 B/C ↔ 项目」
- 目标：用 Jaccard / Cosine 找相似兴趣同伴，推荐其 Star 过、你尚未发现的项目；**不调用大模型**

## 交付

| 项 | 内容 |
| --- | --- |
| 图算法 | `unilike.graph.similarity`（Jaccard、二值 Cosine）+ `collaborative_recommend` |
| 持久化 | 迁移 `20261213_0003`：`discovery_peers` / `discovery_peer_objects` |
| REST | `GET/POST/DELETE /v1/discovery/peers`；`GET /v1/discover?mode=auto\|personal\|collaborative` |
| MCP | `unilike_discover` 同 mode；解释含支持同伴与 Jaccard 权重 |
| Web | Discover 模式切换 + 同伴 JSON 录入 / 撤销 |
| 契约 | API_SPEC、DATA_MODEL、MCP_SPEC、AGENT_CAPABILITIES 已同步 |
| 算法版本 | `discover-collaborative-v1`；`data_scope=authorized_peers` |

## 图示验收（固定集合）

你：FastMCP、Karakeep、Dify → 用户 B 重叠更高 → 首推 **项目 E**（用户 B 有、你没有）。测试：`tests/test_graph_collaborative.py`。

## 诚实边界

- 同伴语料必须本人确认同意写入；禁止静默爬取他人私库当群体证据。
- 无同伴或相似度不足 → `insufficient_peers`，不伪造背书。
- MCP 暂不写 peers（仅 REST/Web）。

## 验证

| 命令 | 结果 |
| --- | --- |
| `uv run pytest -q` | 62 passed |
| `npm --prefix apps/web run typecheck` | 通过 |
| `npm --prefix apps/web run build` | 通过 |
