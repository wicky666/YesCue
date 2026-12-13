# UniLike 仓库与维护（v0.1 起）

产品决策：GitHub 上的 **`wicky666/UniLike`** 是对外的 **Open Core 初始版本**（Scout / v0.1），不是个人草稿夹。云端网络、计费、远程 MCP 另仓或另 tag，不混进默认分支的「能跑的本地核心」。

## 为什么这样建仓

| 选择 | 做法 | 原因 |
| --- | --- | --- |
| 仓库名 | `UniLike` | 品牌即产品；避免 `unilike-web` / `scout` 等实现名 |
| 可见性 | **Public** | Open Core：工具开源，网络与托管收费；fork 拿不到授权关系图 |
| 默认分支 | `main` | 任何时候 `main` 应能本地跑通 v0.1 |
| 许可证 | MIT | 降低采用摩擦；商业能力走服务而非闭源核心 |
| 描述 | Early Discovery for people and agents | 首页主张，不是「又一个收藏夹」 |
| Topics | `mcp`, `early-discovery`, `endorsement`, `github`, `open-core` | 让 Agent 与开发者搜到正确品类 |
| 首发 tag | `v0.1.0` | 冻结「初始版本」叙事；之后用 SemVer |

**不要做：** 把本地 `.local/`、Star 导出、配对码、Token 推进 GitHub；不要用 `gh-pages` 暴露私有库；不要把 Promoted ranking 写进开源默认排序。

## 分支与发布

```text
main              可安装的 OSS 核心（保护：需 PR）
feat/*  fix/*     短生命周期；合入 main 后删
p2-*              仅当 WBS 明确时保留，完成后合入
v0.1.0, v0.2.0    带说明的 annotated tag
```

- `main` 禁止 force-push。  
- 不从本机 Agent **自动**推送；每次发布由 Founder 或明确指令触发。  
- 破坏性契约（REST/MCP 字段删除）必须先改 `docs/design/*` 再改代码，并升 **次版本**。

## 日常维护节奏

1. **产品：** 新能力是否服务 Early Discovery（特定人群关注 + 整体仍低热）？是否可解释？  
2. **契约：** 同步 API_SPEC / MCP_SPEC / DATA_MODEL。  
3. **实现：** Modular Monolith 包边界；禁止为云原生而拆服务。  
4. **验证：** `pytest` + Web typecheck；涉及 UI 再跑 Playwright。  
5. **回写：** TASKS 勾选、PROJECT-STATUS、脱敏报告。  
6. **发布：** tag + GitHub Release 短说明（用户能做什么，而不是文件列表）。

Issues 建议标签：`product`, `engine`, `mcp`, `web`, `docs`, `good-first-engine`。  
安全问题不要公开 Issue 贴 Token 或导出。

## 与商业仓的边界

| 在本仓 | 不在本仓 |
| --- | --- |
| 本地引擎、Web、STDIO MCP、文档 | 支付、托管集群、客户数据 |
| 授权同伴 CF（用户自己写入的语料） | 静默抓取他人私库当群体证据 |
| MIT 核心 | 企业合同与私有适配器（可另仓） |

Founder 仍单独批准：对外宣传站点、付费、远程部署、许可证变更。
