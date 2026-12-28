# 山行图鉴 · GitScape

18 张技术卡、9 枚山水纹样和一组可组合的路标。全部由本地 SVG 路径绘制，采用同一套石青、松绿、雾蓝和暖橘配色；不依赖字体图标、表情、远程图片或浏览器脚本。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../examples/pixel-kit-dark.webp">
  <img src="../examples/pixel-kit-light.webp" alt="山水纹样的 32 与 16 像素样例、分类技术卡片、路标及窄屏卡片实际渲染图" width="760">
</picture>

## 山水纹样

| 纹样 | ID | 推荐用途 |
| --- | --- | --- |
| ![层峦](./landscape/summit.svg) 层峦 | `summit` | 数据、积累 |
| ![听松](./landscape/pine.svg) 听松 | `pine` | 长期维护 |
| ![江舟](./landscape/ferry.svg) 江舟 | `ferry` | 交付、发布 |
| ![山亭](./landscape/pavilion.svg) 山亭 | `pavilion` | 项目集合 |
| ![石桥](./landscape/bridge.svg) 石桥 | `bridge` | 集成、接口 |
| ![流泉](./landscape/falls.svg) 流泉 | `falls` | 活动、流水线 |
| ![疏竹](./landscape/bamboo.svg) 疏竹 | `bamboo` | 文档、知识库 |
| ![云月](./landscape/moon.svg) 云月 | `moon` | 博客、随笔 |
| ![引灯](./landscape/lantern.svg) 引灯 | `lantern` | 导览、工具 |

所有纹样遵循 16 × 16 整数像素网格。生成时项目链接使用 16px 图标，章节标题及路标内部使用 32px，避免非整数缩放。直接引用源 SVG 时也推荐整数倍大小。

**不用提供自己的 SVG 文件：** 在主页配置加入下列映射。仓库名不区分大小写，未入选的项目不会因此被置顶；已有 `project_icons` 自定义文件优先。留空仍是原来的文字链接。

```toml
[project_motifs]
Spoon-Knife = "ferry"
"example.site" = "pine"

[section_motifs]
projects = "lantern"
activity = "falls"
metrics = "summit"
```

章节纹样可单独定制，标题与 `waypoints` 路标同步，无需修改 SVG 或重复配置。未指定的章节使用内置纹样。

## 技术卡

**编程语言**　`python` · `cpp` · `java` · `kotlin` · `go` · `rust`

<p>
  <img src="./skills/python.svg" alt="Python">
  <img src="./skills/cpp.svg" alt="C++">
  <img src="./skills/java.svg" alt="Java">
  <img src="./skills/kotlin.svg" alt="Kotlin">
  <img src="./skills/go.svg" alt="Go">
  <img src="./skills/rust.svg" alt="Rust">
</p>

**Web 与界面**　`javascript` · `typescript` · `html` · `css` · `react` · `vue`

<p>
  <img src="./skills/javascript.svg" alt="JavaScript">
  <img src="./skills/typescript.svg" alt="TypeScript">
  <img src="./skills/html.svg" alt="HTML">
  <img src="./skills/css.svg" alt="CSS">
  <img src="./skills/react.svg" alt="React">
  <img src="./skills/vue.svg" alt="Vue">
</p>

**工程工具与移动端**　`git` · `githubactions` · `docker` · `shell` · `markdown` · `android`

<p>
  <img src="./skills/git.svg" alt="Git">
  <img src="./skills/githubactions.svg" alt="GitHub Actions">
  <img src="./skills/docker.svg" alt="Docker">
  <img src="./skills/shell.svg" alt="Shell">
  <img src="./skills/markdown.svg" alt="Markdown">
  <img src="./skills/android.svg" alt="Android">
</p>

```sh
python -m gitscape --user octocat --components skills --skills cpp,rust,go,git,docker --offline
```

卡片按所选顺序输出。图标、文字与像素边框是独立层：窄于 390 像素的视口会换成 112 × 80 紧凑版，其余使用 148 × 54 横版。深浅色均为本地适配，保留原有图标 ID 和嵌入方式。若只想嵌入卡片，直接复制生成的 `<picture>` 和对应文件，保留响应式切换。

## 山行路标

在 `components` 中加入 `waypoints`，会按配置的先后顺序生成指向实际存在的可导航章节的路标（原有精选项目、开发动态、开发统计，以及[五种新组件](./components.md)）。支持 GitHub 的命名锚点和本地预览的跳转。路标使用独立深浅色图片，不依赖交互脚本；窄屏自然换行。

可以在同一组路标后附加**最多三个**自定义链接；将 `waypoint_links` 放在 TOML 根级（在第一个 `[表名]` 之前），或账号对应配置内。目标仅允许不含登录凭据的 HTTPS 链接，不读取链接目标的内容；标签控制在四个汉字或八个显示列以内。只选 `waypoints` 时，如果有自定义链接就仅显示这些链接；否则显示公共仓库和贡献日历。

```toml
components = ["banner", "intro", "waypoints", "skills", "projects", "footer"]
skills = ["cpp", "python", "react", "docker"]
waypoint_links = [
    { label = "文档", url = "https://docs.github.com/", motif = "bamboo" },
    { label = "示例站", url = "https://example.org/", motif = "moon" },
]

[section_motifs]
projects = "lantern"
```

## 离线试用与二次开发

```sh
# 使用图标、技术卡和所有组件的静态图库；不需要 GitHub 数据
python -m gitscape.catalog
# 完整页面（包含示例快照、自定义图标、山水纹样和路标）
python -m gitscape --config examples/custom/profile.toml --offline
# 单独的原生导航组件；不需要快照
python -m gitscape --user octocat --components waypoints --offline
```

第一个命令生成 `output/catalog/preview.html`，并将 18 枚独立技术图标导出到 `output/catalog/glyphs/`；每枚直接使用卡片内原始路径，支持 16px 或整数倍引用，无须裁剪图片。页面完全内嵌当前目录的 SVG，打开就能看到最新图库，跟随系统明暗主题。图库使用 HTML/CSS 专用于本地预览；发布到 GitHub 的 README 只使用标准 HTML 图片、`picture` 与链接。实际 GitHub 的图片代理、主题及 Markdown 渲染由 GitHub 控制，与本地浏览器可能略有差别。

新增纹样应保持独立的 16 × 16 viewBox 和整数路径、`title` 与 `desc`，并加入 `gitscape/landscape.py` 和图鉴。技术卡沿用现有的 148 × 54 viewBox、独立 glyph、plate 与两个文字节点，由现有构建器生成 112 × 80 紧凑版。图鉴分类位于 `gitscape/catalog.py`；离线测试检查库存完整性与两种几何布局是否保持一致。

[查看可组合的山行组件库](./components.md) · [返回完整组件列表及发布说明](../README.md#gallery)
