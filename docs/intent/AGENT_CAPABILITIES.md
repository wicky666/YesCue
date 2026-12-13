# Agent 可调用能力矩阵

目标话术示例：

> 调用 UniLike，寻找最近 30 天内，与我的兴趣高度匹配、受到独立开发者关注、GitHub Star 低于 500、具备进一步商业化研究价值的开源项目。

幻灯片中的协同过滤示例（你 ↔ 用户 B/C ↔ 项目）对应 **`mode=collaborative`**：Jaccard / Cosine，**不调用大模型**。

| 愿景能力 | MCP / API | 当前状态 | 说明 |
| --- | --- | --- | --- |
| 兴趣画像 | `unilike_get_profile` | **可用** | 本人私有认可 |
| 相似用户 | `unilike_discover` → `similar_peers` | **可用（授权同伴）** | 需 `POST /v1/discovery/peers` 写入经同意的同伴语料 |
| 协同推荐未关注项目 | `unilike_discover` `mode=collaborative` | **可用（授权同伴）** | 推荐同伴有、你没有的项目；解释含支持同伴与 Jaccard 权重 |
| 价值图谱 | `GET /v1/graph` | **可用** | 人–对象二分图 + `early_items`；Web `/graph`；无 LLM |
| 个人主题发现 | `unilike_discover` `mode=personal` | **可用** | 近 30 天 / stars&lt;500 / indie 启发式等 |
| 自动选择 | `mode=auto` | **可用** | 有同伴语料走协同，否则走个人匹配 |
| 发现者排名 / 趋势 / 全球共识 | — | 不可用 | 需更大规模授权网络与账本 |
| 写入认可 | `unilike_endorse` | **可用** | Web 逐笔批准 |

## 协同过滤（与图示一致）

1. 你的已知集：本地 Star + 认可的 GitHub repo id。  
2. 同伴集：仅来自**明确同意**写入的 peer corpus（不是偷偷拉别人私库）。  
3. Jaccard / Cosine 找相似同伴。  
4. 推荐：同伴有、你没有的对象；分数 = 相似同伴 Jaccard 之和。

```json
{
  "name": "unilike_discover",
  "arguments": { "mode": "collaborative", "limit": 10 }
}
```

无同伴语料时返回 `insufficient_peers`，不会伪造群体背书。

## 四引擎与可解释性（D024）

| Engine | 作用 |
| --- | --- |
| Profile | 认可 → 兴趣特征（现行 `unilike_get_profile` / `profile-v1`） |
| Graph | Jaccard / Cosine 等关联强度（授权同伴） |
| Discovery | 候选 + 排序（`unilike_discover`） |
| Trust | 信誉与历史验证（未独立产品化） |

Agent 拿到的应是「分数 + 为什么 + 版本 + 数据范围 + 样本是否足够」，不是孤立的 95 分。

## MCP 商业化预留（D025）

本地 STDIO；云端将要 Streamable HTTP + OAuth + 细粒度 scope。当前凭证的 read **不等于** `endorsements:write`。写入仍须 Web 逐笔批准。
