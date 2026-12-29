# 山行组件库

GitScape 的五种可选视图，沿用像素山水主题、离线 SVG、现有数据采集与配置。可以只生成某一种，也可以和横幅、导航、开发统计等任意排序组合。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../examples/components/gallery-dark.webp">
  <img src="../examples/components/gallery-light.webp" width="760" alt="实际公开示例中的状态牌、技术栈墙、项目卡、更新日志、社交链接卡及窄屏样式">
</picture>

上图从实际生成的公开 octocat 示例选择各组件，状态牌和网站入口仅作演示；动态项目及日期来自仓库内的公开快照。组件图鉴可在本地重建，并显示当前系统的配色：

```sh
python -m gitscape.catalog --components
```

打开 `output/catalog/components.html` 查看。图鉴自包含，不需要服务器、网络或令牌。

## 五种组件

| ID | 内容与数据来源 | 暂无数据时 |
| --- | --- | --- |
| `project_cards` | 最多六张精选项目卡，使用与 `projects` 一致的置顶顺序、公开仓库记录、简介、官方发布和入口配置 | 显示暂无公开自有项目 |
| `changelog` | 每仓库最近有效动态，按时间倒序，最多八条；保留实际日期、类型和事件链接 | 显示暂无公开项目动态 |
| `stack_wall` | 按所选技能第一次出现的类别排列，组内保持 `skills` 选择顺序；和原技术卡共用相同图标与源文件 | 需选择至少一张技术卡 |
| `social` | 最多六张主动配置的 HTTPS 社交/网站链接卡，显示标签及实际主机名，不读取网页 | 未配置时只显示真实的 GitHub 主页入口 |
| `status` | 一张手工配置的近况牌，可选择山水纹样；明确标识为手动配置 | 显示未设置状态，不推断在线或忙碌状态 |

前三种视图与原有 `projects`、`recent` 和 `skills` 数据并不独立：它们是同一份数据的另一种展示。建议每对优先选其一以减少版面重复。如果刻意同时选择，项目/日志共用一次公开仓库及动态查询，两个技术卡视图共用同一批 SVG。

**图鉴与正式页面区别：** 图片采用统一的像素框、内嵌可访问文字与原始图标路径；所有链接在 README 的 HTML 上，SVG 内不读取外部资源。320px 窄屏可选择 224px 的项目、日志和状态变体，技术卡片沿用现有 112px 紧凑版。长字符串有明确省略号，完整受限内容保留在替代文字或链接区域；GitHub 图片代理、主题与 Markdown 渲染可能与本地浏览器略有差异。

## 完整组合示例

[examples/components/profile.toml](../examples/components/profile.toml) 是可离线运行的现成配置：

```sh
python -m gitscape --config examples/components/profile.toml --offline --components banner,status,waypoints,stack_wall,project_cards,changelog,social,footer
```

打开终端打印的 `preview.html`。显式组件顺序会成为输出目录后缀，与已有默认自定义示例分开。静态组件不依赖公开快照，可为任意有效登录名单独离线生成：

```sh
python -m gitscape --user octocat --components status,social --offline
python -m gitscape --user octocat --components stack_wall --skills python,cpp,react,git --offline
python -m gitscape --user octocat --components project_cards --offline
python -m gitscape --user octocat --components changelog --offline
```

末两条需要当前账号匹配的公开快照；对于新的账号，先使用相同组件配置在线生成一次。不会把 octocat 的数据当成其他人的数据。

## 配置组合

复制以下配置到自己主页的 `.gitscape/profile.toml`（在已有 TOML 中只保留相应选项的一个定义）。列表顺序就是最终页面顺序，不需要改源码。

```toml
components = ["banner", "status", "social", "stack_wall", "project_cards", "changelog", "footer"]
skills = ["python", "cpp", "react", "git", "docker"]
social_links = [
    { label = "文档", url = "https://docs.github.com/", motif = "bamboo" },
    { label = "示例站", url = "https://example.org/", motif = "moon" },
]
pinned_projects = ["Hello-World"]

[status]
title = "正在整理项目"
note = "完善项目文档与开发笔记。"
motif = "lantern"

[section_motifs]
project_cards = "summit"
changelog = "falls"
stack_wall = "bamboo"

[project_motifs]
Hello-World = "pavilion"
```

- `social_links` 放在 TOML 根级（或账号配置内）；每项需提供 `label`、不含认证凭据的 HTTPS `url` 和内置 `motif`。最多六项，标签不超过 32 显示列；不自动读取网页标题或 favicon。
- `[status]` 中标题必填、说明可选、纹样默认引灯。标题最多 36 显示列，说明最多 160 显示列；中文通常占两列。没有状态表时生成未设置状态的占位牌。不会添加或伪造更新时间。
- `project_cards` 沿用 `pinned_projects`、`names`、`captions`、`project_links`、`project_icons`、`project_motifs`。自有 SVG 仍优先作为仓库链接旁的图标，不被内嵌到新卡片；卡片使用独立编号标记。
- `[section_motifs]` 可以指定新老组件的章节图标；启用 `waypoints` 时，同一章节的入口纹样随之更新。

## 发布和独立嵌入

现有 Action 的 `components` 和 `skills` 输入同样适用。只有要展示新组件时才修改配置，默认主页的组件集合不会改变。维护新入口或状态表时应使用个人仓库中的 TOML。

只嵌入某个组件：复制生成 README 中对应的整段 HTML 和该段引用的 `assets/components/`、`assets/landscape/` 等图片。保留 `picture` 中的深浅色、紧凑版来源；复制导航时需同时保留其对应的命名锚点。所有公开动态按原有 GitScape 数据口径生成，不增加 API 请求、外部图床或依赖。

[返回山行图鉴](./README.md) · [返回 GitScape 使用说明](../README.md#gallery)
