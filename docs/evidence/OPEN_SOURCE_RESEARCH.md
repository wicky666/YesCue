# 开源调研与取舍

核验日期 2026-12-12。通过 GitHub 仓库元数据、提交搜索与固定 SHA 文件读取抽查，以下 11 个仓库的归档标志均为 false。日期和活动仅描述所选提交，包含文档及工具变更，无法据此判断持续维护、人力、安全性或发布质量。抽样提交可能来自非默认分支。未运行第三方代码，也未将参考代码纳入仓库。

## 三项优先结论

**Karakeep 的入口和数据访问。** 固定快照中，index 载入多组工具并启动 STDIO，shared 通过 API 地址和 Bearer 凭据配置 SDK、集中注册工具。bookmarks 定义搜索输入、游标、只读提示和删除处理，utils 提供精简返回和错误映射。UniLike 采用小输入、可翻页、结构化证据和明确写入反馈。两个 Python 入口直接共用应用服务，省去本地 MCP 对常驻 HTTP 的读取依赖。用户对同一个项目可以同时保留 Star 和不同来源的判断，撤回针对具体关系。官方提供自托管与云端方案，可用于设计访谈，无法推出收入、利润或 UniLike 的付费转化。[官方 MCP](https://docs.karakeep.com/integrations/mcp/) · [官方托管与自部署](https://karakeep.com/pricing/)

**Nostr 的语义。** NIP-01 提示将主体、时间、事件类型与目标拆开。NIP-25 的 kind 7 表达对事件的反应，emoji 可能具有多种含义。NIP-73 的外部 ID 可启发跨站对象键，NIP-85 的外部主体与服务方声明有助区分观察事实和第三方计算。仅吸收语义分离。公开广播和签名体系会改变私有、撤回、删除边界，本期采用本地关系表。

**官方 Python SDK 的兼容边界。** 快照的 pyproject 声明 Python >=3.11，示例使用 `mcp.server.MCPServer`。开发机 Python 3.12 满足该下限。快照仅供阅读，P1-01 按发行版验证可安装性、握手、工具 Schema 与错误映射后固定版本。客户端联调需记录实际协商值。[Tools 版本参考](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) · [STDIO](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)

## 复核索引

### Karakeep

[karakeep-app/karakeep](https://github.com/karakeep-app/karakeep) · [7e5d87b0fb374492f11983385f5d2826f45cbf48](https://github.com/karakeep-app/karakeep/commit/7e5d87b0fb374492f11983385f5d2826f45cbf48)  
2026-12-06 UTC，移动端发版准备。[AGPL v3](https://github.com/karakeep-app/karakeep/blob/7e5d87b0fb374492f11983385f5d2826f45cbf48/LICENSE)。  
[apps/mcp/src/index.ts](https://github.com/karakeep-app/karakeep/blob/7e5d87b0fb374492f11983385f5d2826f45cbf48/apps/mcp/src/index.ts) · [apps/mcp/src/shared.ts](https://github.com/karakeep-app/karakeep/blob/7e5d87b0fb374492f11983385f5d2826f45cbf48/apps/mcp/src/shared.ts) · [apps/mcp/src/bookmarks.ts](https://github.com/karakeep-app/karakeep/blob/7e5d87b0fb374492f11983385f5d2826f45cbf48/apps/mcp/src/bookmarks.ts) · [apps/mcp/src/utils.ts](https://github.com/karakeep-app/karakeep/blob/7e5d87b0fb374492f11983385f5d2826f45cbf48/apps/mcp/src/utils.ts)

极简录入、工具注册、分页和精简输出。业务独立实现，复用前评估网络服务条款。

### Nostr NIPs

[nostr-protocol/nips](https://github.com/nostr-protocol/nips) · [f6a79e472742d4fe925337906ce0adf0a771fff9](https://github.com/nostr-protocol/nips/commit/f6a79e472742d4fe925337906ce0adf0a771fff9)  
2026-12-11 UTC，文字修订。[README 声明 NIPs 属于公有领域](https://github.com/nostr-protocol/nips/blob/f6a79e472742d4fe925337906ce0adf0a771fff9/README.md)。  
[01.md](https://github.com/nostr-protocol/nips/blob/f6a79e472742d4fe925337906ce0adf0a771fff9/01.md) · [25.md](https://github.com/nostr-protocol/nips/blob/f6a79e472742d4fe925337906ce0adf0a771fff9/25.md) · [73.md](https://github.com/nostr-protocol/nips/blob/f6a79e472742d4fe925337906ce0adf0a771fff9/73.md) · [85.md](https://github.com/nostr-protocol/nips/blob/f6a79e472742d4fe925337906ce0adf0a771fff9/85.md)

分别参考事件、反应、外部标识和服务方声明。规范的声明范围不能外推到客户端实现。

### OpenRank algorithms

[openrankprotocol/algos](https://github.com/openrankprotocol/algos) · [8d3e74d57b1f98c9588f309e289acea398b39f65](https://github.com/openrankprotocol/algos/commit/8d3e74d57b1f98c9588f309e289acea398b39f65)  
2026-04-01 UTC，添加 README。[许可未确认](https://github.com/openrankprotocol/algos/blob/8d3e74d57b1f98c9588f309e289acea398b39f65/README.md)。  
[Cargo.toml](https://github.com/openrankprotocol/algos/blob/8d3e74d57b1f98c9588f309e289acea398b39f65/Cargo.toml) · [src/main.rs](https://github.com/openrankprotocol/algos/blob/8d3e74d57b1f98c9588f309e289acea398b39f65/src/main.rs) · [src/eigen_trust.rs](https://github.com/openrankprotocol/algos/blob/8d3e74d57b1f98c9588f309e289acea398b39f65/src/eigen_trust.rs)

源码有固定邻居数、迭代数和初始信任权重。只研究参数敏感性，禁止引入代码。

### Brainstorm

[Pretty-Good-Freedom-Tech/brainstorm](https://github.com/Pretty-Good-Freedom-Tech/brainstorm) · [54870aca3995be7f621bddcd34add577ad980f8f](https://github.com/Pretty-Good-Freedom-Tech/brainstorm/commit/54870aca3995be7f621bddcd34add577ad980f8f)  
2026-02-25 UTC，小幅编辑。[AGPL v3](https://github.com/Pretty-Good-Freedom-Tech/brainstorm/blob/54870aca3995be7f621bddcd34add577ad980f8f/LICENSE)。  
[README.md](https://github.com/Pretty-Good-Freedom-Tech/brainstorm/blob/54870aca3995be7f621bddcd34add577ad980f8f/README.md) · [package.json](https://github.com/Pretty-Good-Freedom-Tech/brainstorm/blob/54870aca3995be7f621bddcd34add577ad980f8f/package.json) · [index.js](https://github.com/Pretty-Good-Freedom-Tech/brainstorm/blob/54870aca3995be7f621bddcd34add577ad980f8f/index.js)

README 自述 alpha，列出个性化 GrapeRank。入口引用 NIP-85 生成及发布模块。仅研究信任主体差异，避免引入 relay 与传播个人关系。

### linkding

[sissbruecker/linkding](https://github.com/sissbruecker/linkding) · [33a9c58f57225a81d820ebd47bae653264fcbc59](https://github.com/sissbruecker/linkding/commit/33a9c58f57225a81d820ebd47bae653264fcbc59)  
2026-12-06 UTC，调整 Python 与镜像版本。[MIT](https://github.com/sissbruecker/linkding/blob/33a9c58f57225a81d820ebd47bae653264fcbc59/LICENSE.txt)。  
[README.md](https://github.com/sissbruecker/linkding/blob/33a9c58f57225a81d820ebd47bae653264fcbc59/README.md) · [bookmarks/models.py](https://github.com/sissbruecker/linkding/blob/33a9c58f57225a81d820ebd47bae653264fcbc59/bookmarks/models.py)

观察 Bookmark 的 owner、shared 与同用户查重。借鉴低摩擦管理，独立处理多来源。复用需核对版权和许可声明。

### Hypothesis

[hypothesis/h](https://github.com/hypothesis/h) · [30ef997a35b1570748e4b015cecba707727a1f15](https://github.com/hypothesis/h/commit/30ef997a35b1570748e4b015cecba707727a1f15)  
2026-11-24 UTC，更新 UI 依赖。[BSD 2 条款](https://github.com/hypothesis/h/blob/30ef997a35b1570748e4b015cecba707727a1f15/LICENSE)。  
[h/models/annotation.py](https://github.com/hypothesis/h/blob/30ef997a35b1570748e4b015cecba707727a1f15/h/models/annotation.py)

标注持有人、共享标志、原 URL 和规范 URL 分列。借鉴原始证据与索引分离，分发时复核声明与免责声明。

### Dokieli

[dokieli/dokieli](https://github.com/dokieli/dokieli) · [bcd7e1e752784d2fedfa5460e8275e2c2821dccb](https://github.com/dokieli/dokieli/commit/bcd7e1e752784d2fedfa5460e8275e2c2821dccb)  
2026-12-11 UTC，调整 Firefox 布局。[Apache 2.0（源码）](https://github.com/dokieli/dokieli/blob/bcd7e1e752784d2fedfa5460e8275e2c2821dccb/LICENSE)。  
[README.md](https://github.com/dokieli/dokieli/blob/bcd7e1e752784d2fedfa5460e8275e2c2821dccb/README.md) · [package.json](https://github.com/dokieli/dokieli/blob/bcd7e1e752784d2fedfa5460e8275e2c2821dccb/package.json) · [src/dokieli.js](https://github.com/dokieli/dokieli/blob/bcd7e1e752784d2fedfa5460e8275e2c2821dccb/src/dokieli.js)

跨站标注与身份交互参考。README 单列媒体默认 CC BY 4.0，素材需另核。

### EAS

[ethereum-attestation-service/eas-contracts](https://github.com/ethereum-attestation-service/eas-contracts) · [e6e970286ff18bbdfc5d8eff2742c5ece46040e4](https://github.com/ethereum-attestation-service/eas-contracts/commit/e6e970286ff18bbdfc5d8eff2742c5ece46040e4)  
2026-07-16 UTC，合并 resolver 变更。[MIT](https://github.com/ethereum-attestation-service/eas-contracts/blob/e6e970286ff18bbdfc5d8eff2742c5ece46040e4/LICENSE)。  
[contracts/EAS.sol](https://github.com/ethereum-attestation-service/eas-contracts/blob/e6e970286ff18bbdfc5d8eff2742c5ece46040e4/contracts/EAS.sol)

attest、委托、revoke 的动作区分可借鉴。链上永久记录与本地删除需求有冲突，避免引入合约及其依赖。

### MCP Python SDK

[modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk) · [51a5962b1e246802a2cca54e8fdf81799c2a30fb](https://github.com/modelcontextprotocol/python-sdk/commit/51a5962b1e246802a2cca54e8fdf81799c2a30fb)  
2026-12-12 UTC，HTTP 会话取消处理。[MIT](https://github.com/modelcontextprotocol/python-sdk/blob/51a5962b1e246802a2cca54e8fdf81799c2a30fb/LICENSE)。  
[README.md](https://github.com/modelcontextprotocol/python-sdk/blob/51a5962b1e246802a2cca54e8fdf81799c2a30fb/README.md) · [pyproject.toml](https://github.com/modelcontextprotocol/python-sdk/blob/51a5962b1e246802a2cca54e8fdf81799c2a30fb/pyproject.toml) · [src/mcp/server/__init__.py](https://github.com/modelcontextprotocol/python-sdk/blob/51a5962b1e246802a2cca54e8fdf81799c2a30fb/src/mcp/server/__init__.py) · [src/mcp/server/stdio.py](https://github.com/modelcontextprotocol/python-sdk/blob/51a5962b1e246802a2cca54e8fdf81799c2a30fb/src/mcp/server/stdio.py)

官方 SDK 为首选。核对 Python 要求、STDIO、发行包与间接依赖，锁版并实测客户端。

### FastMCP

[PrefectHQ/fastmcp](https://github.com/PrefectHQ/fastmcp) · [ee09c36d812a545ffd1b7fd04544d09881cdcaba](https://github.com/PrefectHQ/fastmcp/commit/ee09c36d812a545ffd1b7fd04544d09881cdcaba)  
2026-12-12 UTC，更新变更日志。[Apache 2.0](https://github.com/PrefectHQ/fastmcp/blob/ee09c36d812a545ffd1b7fd04544d09881cdcaba/LICENSE)。  
[README.md](https://github.com/PrefectHQ/fastmcp/blob/ee09c36d812a545ffd1b7fd04544d09881cdcaba/README.md) · [pyproject.toml](https://github.com/PrefectHQ/fastmcp/blob/ee09c36d812a545ffd1b7fd04544d09881cdcaba/pyproject.toml) · [fastmcp_slim/fastmcp/server/server.py](https://github.com/PrefectHQ/fastmcp/blob/ee09c36d812a545ffd1b7fd04544d09881cdcaba/fastmcp_slim/fastmcp/server/server.py)

独立项目有 FastMCP.tool 注册入口。只作为备选，避免双 SDK 适配及版本分叉。

### Trust Graph

[trustgraph/trustgraph](https://github.com/trustgraph/trustgraph) · [66bacf03cfb2deaf32a517e650248eaa8abff129](https://github.com/trustgraph/trustgraph/commit/66bacf03cfb2deaf32a517e650248eaa8abff129)  
2026-12-06 UTC，开发工具更新。[Apache 2.0](https://github.com/trustgraph/trustgraph/blob/66bacf03cfb2deaf32a517e650248eaa8abff129/license.md)。  
[README.md](https://github.com/trustgraph/trustgraph/blob/66bacf03cfb2deaf32a517e650248eaa8abff129/README.md)

README 将签名声明、评价者与目标联系起来，明示早期状态。仅列概念参考，未认定是原讨论唯一所指。

## 仍需处理的证据缺口

- OpenRank 此快照根目录 `LICENSE`、`LICENSE.md` 路径返回 404，Cargo.toml 未列 license，README 泛称开源。保留许可未知状态。Dokieli 纪要中的 [旧路径](https://github.com/linkeddata/dokieli) 已解析为上列仓库。
- Trust Graph 的目标描述符合信誉网络方向，当前证据限于协议说明。同名 AI 项目排除在本轮比较之外。
- P1 只计划使用官方 MCP SDK。引入实际软件包时记录版本、依赖树、许可证及 NOTICE 等分发要求。若考虑修改并联网提供 AGPL 软件，先复核第 13 条、实际组合方式和源代码提供安排，再交 Founder 决策。[AGPL 原文](https://www.gnu.org/licenses/agpl-3.0.html#section13)
- GitHub 的本人导入与未来聚合服务分开评估。现阶段只读取本人授权的 Star，限制重试，禁止转售个人信息。共享、再分发、商业聚合前重新核查权限、用途与平台条款。[Starring](https://docs.github.com/en/rest/activity/starring) · [速率限制](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api) · [条款 H](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service#h-api-terms)
