# 2026-12-13 · P2-00 · 个人 Discover

- 负责人：Cursor
- 分支：`p2-discover`
- 决策：D019（G1 通过 + P2 放行）
- 状态：实现完成，待本机真 Token 手工点验 Search

## 交付

| 层 | 内容 |
| --- | --- |
| 算法 | 已知集（Star+认可）排除；主题 Jaccard + 语言加成；`personal_match` 解释 |
| 候选 | 本人 `UNILIKE_GITHUB_TOKEN` 限流 GitHub Search（按画像 Top topics） |
| API | `GET /v1/discover` |
| Web | `/discover` 可点；侧栏启用「发现」 |
| 测试 | `tests/test_discovery.py` |

## 明确不做

- 无群体背书 / support_count  
- 无 Value Graph  
- 无付费墙  

## 验证

| 命令 | 结果 |
| --- | --- |
| `uv run pytest tests/test_discovery.py -q` | 3 passed |
| `uv run pytest -q` | 58 passed |
| `npm run typecheck` / `build` | 通过（含 `/discover`） |

手工：配对后打开「发现」。需已导入 Stars 且 API 配有 GitHub Token。
