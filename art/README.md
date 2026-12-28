# 山行图鉴 · GitScape

十张技术卡、六枚山水纹样和一组可组合的路标。全部由本地 SVG 路径绘制，不依赖字体图标、表情、远程图片或浏览器脚本。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../examples/pixel-kit-dark.webp">
  <img src="../examples/pixel-kit-light.webp" alt="六枚山水纹样、十张技术卡和三枚山行路标的实际渲染图" width="760">
</picture>

## 山水纹样

| 纹样 | ID | 纹样 | ID |
| --- | --- | --- | --- |
| ![层峦](./landscape/summit.svg) 层峦 | `summit` | ![听松](./landscape/pine.svg) 听松 | `pine` |
| ![江舟](./landscape/ferry.svg) 江舟 | `ferry` | ![山亭](./landscape/pavilion.svg) 山亭 | `pavilion` |
| ![石桥](./landscape/bridge.svg) 石桥 | `bridge` | ![流泉](./landscape/falls.svg) 流泉 | `falls` |

使用 16 × 16 整数像素网格。标记以石青、松绿和雾蓝分层，零星暖色留给日光、风帆和屋檐。可以直接使用 SVG，推荐以 16、32、48 像素等整数倍显示。

**给仓库配图，不画自己的文件：** 在主页配置添加下表。仓库名不区分大小写，未入选的项目不会因此被置顶；已有 `project_icons` 自定义文件优先。留空仍是原来的文字链接。

```toml
[project_motifs]
Spoon-Knife = "ferry"
"example.site" = "pine"
```

## 技术卡

**语言**　`python` · `javascript` · `typescript` · `kotlin` · `cpp` · `rust` · `go`

<p>
  <img src="./skills/python.svg" alt="Python">
  <img src="./skills/javascript.svg" alt="JavaScript">
  <img src="./skills/typescript.svg" alt="TypeScript">
  <img src="./skills/kotlin.svg" alt="Kotlin">
  <img src="./skills/cpp.svg" alt="C++">
  <img src="./skills/rust.svg" alt="Rust">
  <img src="./skills/go.svg" alt="Go">
</p>

**开发工具与自动化**　`git` · `docker` · `githubactions`

<p>
  <img src="./skills/git.svg" alt="Git">
  <img src="./skills/docker.svg" alt="Docker">
  <img src="./skills/githubactions.svg" alt="GitHub Actions">
</p>

```sh
python -m gitscape --user octocat --components skills --skills cpp,rust,go,git,docker --offline
```

卡片按所选顺序输出。在生成的 README 里，窄于 390 像素的视口会换成 112 × 80 紧凑版，其余使用 148 × 54 横版。若只想嵌入卡片，直接复制生成的 `<picture>` 和对应文件，保留响应式切换。

## 山行路标

在 `components` 中加入 `waypoints`，会按配置的先后顺序生成指向**精选项目、开发动态和开发统计**的路标，只出现实际可跳转的章节。章节页眉各自也能单独用；不会仅为显示路标查询项目或统计。生成的路标带独立的浅色和深色 SVG，窄屏时在路标之间换行。

```sh
# 离线预览带路标、自定义项目图标和技术卡的完整主页
python -m gitscape --config examples/custom/profile.toml --offline

# 不选上述章节时，显示“公开仓库”和“贡献日历”两个真实入口
python -m gitscape --user octocat --components waypoints --offline
```

[返回完整组件列表及发布说明](../README.md#gallery)
