# A · 竞品与替代路径

2026-12-13 查阅面向用户的公开页面、官方界面图、使用指南、定价与仓库。下文是公开证据复盘，未登录付费账户、未做可用性对照或成交推断。标价是观察当日官网口径，地区和税费另计。

## 用户为什么还会打开 YesCue

| 产品 | 从第一步到回访的实际界面与机制 | 收费逻辑 | 给 YesCue 的决定 |
|---|---|---|---|
| Karakeep | [首页](https://karakeep.com/)从链接、图片、笔记、PDF 进入同一库。[搜索框](https://docs.karakeep.com/help/search-query-language/)支持列表、类型、收藏、归档、失效与排除条件。[MCP](https://docs.karakeep.com/integrations/mcp/)允许客户端操作库和列表。复访靠能找回内容 | [免费自托管和托管免费档，Pro $4/月或 $40/年](https://karakeep.com/pricing/) | P0 借单一输入和自然检索，P1 为有用的查询命名。P3 放弃在本产品里做全文归档、自动打标签竞赛。仅有 MCP 已不足以区分 |
| Raindrop.io | [扩展保存进集合](https://help.raindrop.io/collections/)，集合内可选择列表或视觉浏览。[首页](https://raindrop.io/)展示失效/重复项整理。[连接助手](https://blog.raindrop.io/connect-agent/)后可对自己的库提问和整理，支持断开 | [Pro](https://raindrop.io/pro)围绕深度检索、留存副本和整理便利性 | P0 将权限和撤销放在连接上下文内。P1 精选库只导出所选项目与主动写的公开理由。P3 不复制图墙和网页存储 |
| Readwise Reader | [默认 Triage](https://docs.readwise.io/reader/guides/workflows/library-configuration)以 Inbox、Later、Archive 切换处理阶段。[阅读界面](https://readwise.io/read)中阅读、高亮、回访构成连续动作 | [定价页](https://readwise.io/pricing)显示年付折合 $9.99/月的方案，围绕持续阅读与复习收费 | P0 让用户逐条处理，P1 试用后再问是否保留。稍后看代表意图，不得算作认可 |
| Product Hunt | [公开首页](https://www.producthunt.com/)以每日产品列表进入详情和讨论。[官方规则](https://help.producthunt.com/en/articles/17734306-1-how-product-hunt-works)说明积分与投票并不等同，倡导真实反馈 | [广告位单独销售](https://www.producthunt.com/ads/faq)，有展示与邮件等渠道 | P1 用一条具体问题邀请作者与试用者对话。P2 商业曝光独立标记。P3 禁售背书、拒绝互赞，避免把当日热度解释成质量 |
| Linear | [Triage](https://linear.app/docs/triage)聚合待判断对象，进入条目后键盘选择接受、拒绝、重复或稍后处理。稍后项在约定时间或出现新活动后返回 | [免费档和按成员收费的方案](https://linear.app/pricing)，团队规模与控制能力分层 | P0 列表与详情保持上下文，快捷键可以选项，写入须明确。P1 暂缓到研究时间。P3 不建完整任务系统 |
| Spotify Wrapped | [2025 分享卡](https://newsroom.spotify.com/2025-12-03/2025-wrapped-user-experience/)随内容故事出现，用户主动选择分享。[2026 统计说明](https://newsroom.spotify.com/2026-12-02/wrapped-explained-listening-receipts/)为不同故事定义资格及排除规则 | [Premium](https://www.spotify.com/us/premium/)是订阅产品。没有从分享卡推出其直接订阅贡献 | P1 先呈现可复核的小结，再允许导出。低样本只列事实。P3 不做全球百分位、技能评级、强制社交 |
| GitHub Stars / Lists | [原生 Star、列表与回查](https://docs.github.com/en/get-started/exploring-projects-on-github/saving-repositories-with-stars)几乎没有迁移成本。[Explore、主题和推荐](https://docs.github.com/en/get-started/exploring-projects-on-github/discovering-projects-on-github)已覆盖发现入口 | [平台免费与付费计划](https://github.com/pricing)，不能假设用户会为再次整理付费 | P0 允许用户维持原行为。P1 对比找到新项目与恢复当时理由的时间。如果同样方便就回到判断复用 |
| linkding | [官方页面](https://linkding.link/)主打极简自托管，Chrome/Firefox 扩展直接添加和搜索。无需先构建复杂知识库 | 自托管开源。未核实实际托管收入 | P0 安装说明压缩为成功路径、检查、恢复。P2 再决定是否需要扩展 |

## 两个最值得验证的差异

1. **给我看上次为什么选它。** 同样的候选和同一个问题，比较 GitHub Lists、现用笔记与 YesCue。让参与者复述适用场景、谁写的、是否仍有效。来源与版本是系统事实，个人经验只能由当事人补充。
2. **给我一个符合这项约束、而我还没看过的替代品。** 记录候选来自哪个主题、哪次查询、排除过哪些已知项及为什么匹配。后续加入经许可的使用结果必须通过[同候选盲评](DISCOVERY_EVALUATION.md)。用户信任来自可追溯和能撤销的记录。

## 许可证与独立实现

- Karakeep [固定版 AGPL v3](https://github.com/karakeep-app/karakeep/blob/7e5d87b0fb374492f11983385f5d2826f45cbf48/LICENSE)，参考[工具入口](https://github.com/karakeep-app/karakeep/blob/7e5d87b0fb374492f11983385f5d2826f45cbf48/apps/mcp/src/index.ts)与[注册方式](https://github.com/karakeep-app/karakeep/blob/7e5d87b0fb374492f11983385f5d2826f45cbf48/apps/mcp/src/shared.ts)。本项目只记录交互和协议思路，不移植源码、翻译、图像或样式。修改后通过网络向用户提供服务涉及 AGPL 第 13 条源码提供要求，另行评审。
- linkding [固定版 MIT](https://github.com/sissbruecker/linkding/blob/33a9c58f57225a81d820ebd47bae653264fcbc59/LICENSE.txt)。[MIT 条款](https://opensource.org/license/mit)要求相关副本或实质部分保留声明。此处仍独立实现。其他历史项目沿用[许可证清单](../evidence/OPEN_SOURCE_RESEARCH.md)。
- 商业服务只作公开旅程对比，不搬设计资产。评测出现的仓库名、主题与语言仅作元数据，未引入代码依赖。YesCue 的 [MIT](../../LICENSE) 和 Open Core 范围保持不变。上线前复核依赖、商标与平台使用条件。
