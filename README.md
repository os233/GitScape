<p align="center">
  <picture>
    <source media="(max-width: 560px) and (prefers-color-scheme: dark)" srcset="./examples/horizon-compact-dark.svg">
    <source media="(max-width: 560px)" srcset="./examples/horizon-compact-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="./examples/horizon.svg">
    <img src="./examples/horizon-light.svg" width="720" alt="GitScape · 像素山水">
  </picture>
</p>

<h1 align="center">GitScape</h1>
<p align="center">输入 GitHub 用户名，生成一页像素山水、代表作和贡献曲线。</p>
<p align="center">
  <strong><a href="#quickstart">生成我的主页</a></strong> · <a href="./profile/README.md">查看默认示例</a> ·
  <a href="#featured">展示作品</a> · <a href="#publish">自动发布</a>
</p>

用 Python 3.11+ 标准库生成 README 和 SVG。所有图片随仓库保存，访客无需连接第三方统计服务。

<a id="quickstart"></a>
## 本地试用

先用内置快照试一遍。克隆后可以离线预览，无需令牌。

```sh
git clone https://github.com/os233/GitScape.git
cd GitScape
python -m gitscape --offline
```

打开 `profile/preview.html`，试试 **窄屏** 和 **深色**。窄屏模式把内容限制在 390 像素内，并加载紧凑版图表。切换设置不会改写文件。禁用 JavaScript 时仍可查看跟随系统的静态预览。

<details>
<summary>查看离线示例的两张数据图</summary>

<p align="center">
  <a href="./profile/README.md"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="./examples/preview-dark.webp">
    <img src="./examples/preview.png" width="720" alt="octocat 离线示例的两张实际图表：56 天可见贡献和按公开仓库统计的主要语言">
  </picture></a>
</p>

图中是仓库内 [octocat 公开快照](./profile/snapshot.json) 的实渲结果，不是实时数据。点图可看完整示例。手机会换用独立排版的横幅和图表，不是把桌面图等比缩小。

</details>

准备生成自己的主页时，把下面的 **`octocat` 换成你的 GitHub 登录名**，无需填写 `@` 或网址。

```sh
python -m gitscape --user octocat
```

命令结束时会打印预览文件的完整路径。双击 `output/user-octocat/preview.html` 即可查看，目录名会跟随登录名变化。macOS 和 Linux 如果只有 `python3`，请用它替换命令里的 `python`。

也可以把 [profile.toml](./profile.toml) 里的 `octocat` 换成你的登录名，再运行 `python -m gitscape`。有独立主页仓库时，推荐[在主页仓库维护配置](#config)。

| 想做什么 | 在仓库根目录执行 |
| --- | --- |
| 离线预览作品优先的布局 | `python -m gitscape --config examples/custom/profile.toml --offline` |
| 获取最新公开数据 | `python -m gitscape --user octocat --live` |
| 从上次快照重新生成 | `python -m gitscape --user octocat --offline` |
| 离线做一张横幅 | `python -m gitscape --user octocat --components banner --offline` |
| 查看五种新组合组件图鉴 | `python -m gitscape.catalog --components` |
| 离线打开图鉴、导出独立技术图标 | `python -m gitscape.catalog` |
| 单独生成山行路标，无需快照 | `python -m gitscape --user octocat --components waypoints --offline` |
| 只生成贡献图和统计 | `python -m gitscape --user octocat --components activity,metrics` |
| 置顶两个项目，其余自动补位 | `python -m gitscape --user octocat --pinned-projects Hello-World,Spoon-Knife --live` |
| 自选技术卡片 | `python -m gitscape --user octocat --components banner,skills --skills python,kotlin` |

使用 `--config`、`--components`、`--skills` 或 `--pinned-projects` 时，输出目录名带有组合后缀，以终端打印的路径为准。发布整页只需复制生成目录下的 `README.md` 和存在的 `assets/`。本地预览和缓存文件 `preview.html`、`snapshot.json` 无需上传。

[配置文件](#config) · [组件一览](#gallery) · [自动升级](#updates) · [认证与统计](#metrics) · [构建记录](https://github.com/os233/GitScape/actions/workflows/profile.yml)

<a id="publish"></a>
## 用 GitHub Actions 自动发布

**无需安装 Python，也无需手动填写用户名。** 示例从当前个人主页仓库读取所有者。它会替换根目录的 README 和同名生成图片，已有手写内容请先保存。只需要图片时可跳到[单独引用组件](#embed)。

1. 创建或打开自己的同名公开仓库，例如 `octocat/octocat`。参考 [GitHub 个人主页 README 说明](https://docs.github.com/en/account-and-profile/how-tos/profile-customization/managing-your-profile-readme)。
2. 将 [完整工作流](./examples/profile.yml) 复制到该仓库的 `.github/workflows/gitscape.yml`，提交到默认分支。无需复制 GitScape 的 Python 源码。
3. 提交工作流后，在 **Actions → Update my GitHub profile** 查看结果。也可用 **Run workflow** 选择默认分支并手动刷新。成功后，检查根目录的 README 和个人主页。
4. 后续每天 UTC 21:17（北京时间次日 05:17）定时刷新。只有内容发生变化才会提交。示例使用内置 `GITHUB_TOKEN`，要求仓库允许工作流写入内容及直接推送默认分支。

<details>
<summary>展开复制完整工作流</summary>

```yaml
name: Update my GitHub profile
on:
  workflow_dispatch:
  push:
    paths:
      - '.gitscape/profile.toml'
      - '.gitscape/icons/**'
      - '.github/workflows/gitscape.yml'
  schedule:
    - cron: '17 21 * * *'

permissions:
  contents: write

concurrency:
  group: gitscape-profile
  cancel-in-progress: false

jobs:
  publish:
    if: github.event.repository.name == github.repository_owner && github.ref_name == github.event.repository.default_branch
    runs-on: ubuntu-24.04
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd
      - name: Build profile
        id: profile
        uses: os233/GitScape@stable
        with:
          # config: .gitscape/profile.toml
          username: ${{ github.repository_owner }}
        env:
          GITHUB_TOKEN: ${{ github.token }}
      - name: Publish README and generated images
        env:
          GENERATED: ${{ steps.profile.outputs.directory }}
        run: |
          test -s "$GENERATED/README.md"
          cp "$GENERATED/README.md" README.md
          if [ -d "$GENERATED/assets" ]; then
            mkdir -p assets
            cp -R "$GENERATED/assets/." assets/
            git add -- assets/
          fi
          git add -- README.md
          git diff --cached --check
          if git diff --cached --quiet; then
            echo "Profile already up to date."
            exit 0
          fi
          git -c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' commit -m 'chore: update GitScape profile'
          git push origin "HEAD:$GITHUB_REF_NAME"
```

</details>

<a id="updates"></a>
### 自动跟进通过检查的版本

[完整工作流](./examples/profile.yml) 默认使用 `os233/GitScape@stable`。已有工作流只要把生成步骤的 `uses` 改成这一行，保留原有的 `with` 和 `env` 即可。个人配置仍放在主页仓库。

```yaml
uses: os233/GitScape@stable
```

1. GitScape 的 `main` 收到推送后，[Check GitScape](./.github/workflows/profile.yml) 运行单元测试、离线重建、外部配置检查和在线生成。
2. 全部通过后，单独的发布任务把 [stable 分支](https://github.com/os233/GitScape/tree/stable) 快进到本次测试的提交。检查失败、拉取请求、定时检查和手动检查都不会移动它。重跑旧提交也不会让版本倒退。
3. 主页工作流**下次运行时**自动使用新版本。发布 GitScape 不会立即触发其他仓库。需要马上刷新时，在主页仓库的 Actions 中选择 **Run workflow**。

| 版本方式 | 适用情况 |
| --- | --- |
| `os233/GitScape@stable` | 信任 GitScape 的后续更新，希望自动跟进已通过检查的版本 |
| `os233/GitScape@完整提交SHA` | 需要逐版审核、临时回退或复现某次生成时，使用实际的 40 位提交号 |

**查看版本和回退**　在主页工作流的 **Set up job** 中查找 `Download action repository 'os233/GitScape@stable'`，记录实际的 SHA。要回退时，将 `@stable` 暂时换成上次成功的完整 SHA 并运行工作流。恢复自动跟进时再改回 `@stable`。

如果离线校验和正式发布分属两个任务，可以参考[多任务主页工作流](https://github.com/os233/os233/blob/main/.github/workflows/refresh-profile.yml)。第一个任务检出 `stable`，将实际提交号传给发布任务，确保两次使用同一版 GitScape。

### 集成到已有工作流

以下步骤只生成文件。通过 `steps.profile.outputs.directory` 取得当前运行器上的绝对目录，后续可以自行选择要复制的文件。

```yaml
- uses: os233/GitScape@stable
  id: profile
  with:
    username: ${{ github.repository_owner }}
    components: banner,intro,skills,activity,projects,footer
    skills: python,javascript
    pinned_projects: Hello-World,Spoon-Knife  # 可选，换成你的仓库名
  env:
    GITHUB_TOKEN: ${{ github.token }}
```

| Action 输入 | 用法 |
| --- | --- |
| `username` | 填登录名，或使用上面的仓库所有者表达式。省略时读取配置中的 `user` |
| `config` | 可选，先用 `actions/checkout` 检出主页仓库，再传相对仓库根目录的 TOML 路径，例如 `.gitscape/profile.toml` |
| `components` | 可选，按逗号分隔，顺序决定布局。不填则使用账号的默认组合 |
| `skills` | 可选，按逗号分隔的技术卡片名。显式选组件时要把 `skills` 加入组件列表 |
| `pinned_projects` | 可选，用英文逗号分隔最多 6 个仓库名。[置顶与补位规则](#featured) |
| `live` | 默认 `auto`，提供用户名时在线生成。用 `'true'` 强制刷新，`'false'` 禁止联网。新运行器没有其他用户的快照 |

主页仓库负责提交生成文件。GitScape 的发布任务只更新本仓库的 `stable` 分支。

<a id="config"></a>
## 在个人主页仓库维护配置

想改简介、签名或项目图标时，把配置和图标提交到自己的主页仓库。使用 `@stable` 时，配置和组件库可以分别更新。

1. 将 [examples/custom](./examples/custom) 里的文件复制到主页仓库的 `.gitscape/`。也可以先只创建 `.gitscape/profile.toml`，写一行 `intro = "开源爱好者，喜欢画画。"`。
2. 在上面的工作流中取消 `config: .gitscape/profile.toml` 这一行的注释，保留 `username`。推送到默认分支后，检查 **Actions → Update my GitHub profile**。
3. 今后只编辑 `.gitscape/` 里的源文件。示例工作流监听配置与图标的变更，自动提交的 README 和图片不会触发下一轮。

```text
你的用户名/
├── .github/workflows/gitscape.yml
├── .gitscape/
│   ├── profile.toml
│   └── icons/
│       └── Hello-World.svg
├── README.md                 # 自动生成
└── assets/                   # 自动生成的发布资源
```

以下配置与[可复制示例](./examples/custom/profile.toml)一致。把 `octocat` 和项目名改为自己的。暂时没有 SVG 时，删掉 `project_icons` 这一行即可。

```toml
user = "octocat"
components = ["banner", "signature", "intro", "waypoints", "projects", "skills", "activity", "metrics", "recent", "footer"]
intro = "写程序，也画小图标。"
signature_lines = ["Hello, GitHub!", "Learning by building.", "One step at a time."]
link_title = "我的博客 ↗"
link_url = "https://example.org/"
skills = ["python", "typescript", "cpp", "react", "android", "docker"]
pinned_projects = ["Hello-World", "Spoon-Knife"]
project_layout = "showcase"
project_icons = ["Hello-World"]
footer_text = "See you on GitHub."

waypoint_links = [
    { label = "文档", url = "https://docs.github.com/", motif = "bamboo" },
    { label = "示例站", url = "https://example.org/", motif = "moon" },
]

[section_motifs]
projects = "lantern"

[names]
Hello-World = "Hello World"

[captions]
Hello-World = "我的第一个项目"

[project_links]
Hello-World = { label = "入门教程", url = "https://docs.github.com/zh/get-started/start-your-journey/hello-world" }

[project_motifs]
Spoon-Knife = "ferry"
```

| 要调整的内容 | 配置方法 |
| --- | --- |
| 账号与布局 | `username` 或 `--user` 覆盖文件里的 `user`。已传入用户名时可省略 `user`。组件按 `components` 顺序排列 |
| 简介与链接 | `intro` 显示在主页上方。链接使用 `link_title` 和 HTTPS 地址 `link_url` |
| 打字签名 | 在 `components` 中加入 `signature`。可选的 `signature_lines` 为三句可打印的 ASCII 文本，每句 1 到 29 个字符。减少动态效果时显示第一句 |
| 技术卡片 | `skills` 使用 [art/skills](./art/skills) 中的文件名，省略 `.svg` |
| 项目名称和简介 | 在 `[names]` 和 `[captions]` 下用原始仓库名作键。含点号的名称加引号，例如 `"octocat.github.io" = "博客"` |
| 项目排版和入口 | `project_layout` 选择 `detailed` 或 `showcase`。`[project_links]` 为每个入选项目提供一个额外入口。[查看展示规则](#featured) |
| 路标与章节纹样 | 在 `components` 加入 `waypoints`；可选 `waypoint_links`（最多 3 个 HTTPS 链接）和 `[section_motifs]`，为活动、统计、项目或其他可导航组件挑选纹样 |
| 山水纹样 | 在 `[project_motifs]` 中填写仓库名与[纹样 ID](./art/README.md)。不用提供文件；同一仓库仍优先使用自定义图标 |
| 项目图标 | 把独立的 SVG 文件放进配置旁的 `icons/`，在 `project_icons` 列出仓库名。文件名大小写须与仓库一致，避免和技术卡片同名 |

**配置与覆盖规则**　指定 `config` 后只读取这份 TOML。命令行或 Action 显式输入优先，其次是文件顶层，再其次是 `[profiles.小写登录名]` 中对应账号的配置，最后采用组件默认值。列表整项覆盖。多人共用仓库时，账号专属的子表也需带前缀，例如 `[profiles.octocat.captions]`。可参考[实际主页配置](https://github.com/os233/os233/blob/main/.gitscape/profile.toml)。

**本地预览**　在 GitScape 根目录执行以下命令。第二条假设两个仓库在同一目录下。

```sh
python -m gitscape --config examples/custom/profile.toml --offline
python -m gitscape --config ../octocat/.gitscape/profile.toml --user octocat --live
```

外部配置输出到 `output/user-登录名--configured/`，显式选组件时目录名会继续加后缀。第二次可将 `--live` 换成 `--offline` 复用快照。只有内置的 `octocat` 示例可在首次运行时离线生成动态组件。

**从旧版迁移**　把原配置复制到主页仓库的 `.gitscape/profile.toml`，将引用的 `art/icons/*.svg` 复制到 `.gitscape/icons/`。更新工作流的 `uses` 和 `config`，移除与 TOML 重复的 `components`、`skills` 和 `pinned_projects` 输入。配置文件会随公开仓库发布，令牌只放在 Actions 的环境变量或 Secrets 中。

<a id="gallery"></a>
## 组件一览

| 组件名 | 内容 | 只使用本组件时的数据来源 |
| --- | --- | --- |
| `banner` | 像素山水横幅，自动适应用户名长度 | 本地 |
| `intro` | 默认显示账号，可选简介和 HTTPS 链接 | 本地 |
| `signature` | 三句英文动画签名，支持减少动态效果 | 本地，可选 |
| `waypoints` | 山行路标：章节锚点、可选自定义 HTTPS 入口；独立使用时提供指定入口或默认仓库和贡献日历 | 本地，可选 |
| `skills` | 18 张技术卡片，覆盖编程语言、构建和交付工具；窄屏自动切换为图标在上的布局 | 本地，可选 |
| `activity` | 56 天贡献曲线、总量、活跃天数和峰值 | GitHub 公开贡献日历 |
| `metrics` | GitScape 指数、开发统计和主要语言 | 公开日历、GraphQL 或 REST 搜索、仓库和动态 |
| `projects` | 最多 6 个项目，支持置顶、自动补位、图标、简介和发布链接 | 自有公开仓库与动态 |
| `recent` | 折叠展示最近 8 条项目动态和数据说明 | 自有公开仓库与动态 |
| `footer` | 像素山脊与可选文案 | 本地 |
| `project_cards` | 像素项目卡；沿用精选项目、置顶与自定义图标 | 自有公开仓库与动态，可选 |
| `changelog` | 像素更新日志；沿用最近项目动态与实际日期 | 自有公开仓库与动态，可选 |
| `stack_wall` | 按编程语言、前端、工程工具分类展示技术卡 | 本地，可选 |
| `social` | 自定义 HTTPS 社交或网站入口卡 | 本地，可选 |
| `status` | 手动维护的近况状态牌，不表示实时在线 | 本地，可选 |

<p align="center">
  <img src="./art/skills/cpp.svg" width="148" alt="C++">
  <img src="./art/skills/rust.svg" width="148" alt="Rust">
  <img src="./art/skills/docker.svg" width="148" alt="Docker">
  <img src="./art/skills/githubactions.svg" width="148" alt="GitHub Actions">
</p>

[像素山水图鉴：查看九枚山水纹样、18 张技术卡、独立像素图标和路标用法 →](./art/README.md)

**想要更自由的组件布局？** [山行组件库 →](./art/components.md) 包含五种新组件的实图、组合示例和配置说明。直接通过 `components` 选择和排列它们，老配置默认保持原样。

在 389 像素及以下的视口，生成的主页使用 112 × 80 像素的技术卡片，方便在 320 像素手机上排成两列。更宽的视口沿用 148 × 54 像素的横版。手动复制这组卡片时，请保留 `<picture>` 标签和 `assets/icons/`、`assets/skills-compact/` 两个目录。

<a id="featured"></a>
### 精选项目与自动补位

[![精选项目的详细布局和作品布局，后者在项目名旁提供试用和文档链接](./examples/projects.png)](https://github.com/os233/os233#精选项目)

| 布局 | 每个项目显示的内容 |
| --- | --- |
| `detailed`（默认） | 项目名、可选入口、置顶标记、动态日期和发布链接，下一行显示语言与简介 |
| `showcase` | 项目名旁只留一个入口，下一行用正文字号显示简介。未配置入口时优先显示已有的发布链接 |

项目名始终指向仓库。想让访客直接试用，可以在 `[project_links]` 中按仓库名添加简短的 `label` 和不含账号密码的 HTTPS 地址 `url`。如果配置按账号分组，使用 `[profiles.小写登录名.project_links]`。入口按仓库名匹配，忽略大小写，不会影响入选顺序、最近动态或统计。切换布局时无需重新获取数据。

只想自动展示最近更新的项目，保留默认配置即可。要固定顺序，在工作流生成步骤的 `with` 中加入 `pinned_projects: Hello-World,Spoon-Knife`，或在[独立配置](#config)中设置 `pinned_projects`。命令行和 Action 的显式列表会覆盖文件里的置顶顺序。

- 只填仓库名，省略用户名和 URL。按填写顺序展示，匹配时忽略大小写。重复名称或超过 6 项会在联网前报错。
- 仅展示自己的公开仓库。不存在、私有、已归档、Fork 和同名主页仓库都会跳过，不占位置。
- 有效置顶项目先入选，空位按最新有效动态补齐，最后才选没有动态的仓库。合格项目不足 6 个时按实际数量显示。最近动态独立按时间倒序排列。
- 离线生成只能从已有快照中选择项目。新置顶的仓库没出现时，带上相同的置顶参数运行一次 `--live`。

图标和简介按账号配置。上图的项目使用主页仓库提供的像素图标和中文简介。未配置图标的仓库显示文字链接，未配置简介时使用仓库描述。

<a id="embed"></a>
### 单独引用组件

保留手写 README 时，将生成的四个 `assets/horizon*.svg` 文件复制到自己的 `assets/`，然后插入以下片段。

```html
<picture>
  <source media="(max-width: 560px) and (prefers-color-scheme: dark)" srcset="./assets/horizon-compact-dark.svg">
  <source media="(max-width: 560px)" srcset="./assets/horizon-compact-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="./assets/horizon.svg">
  <img src="./assets/horizon-light.svg" width="720" alt="我的 GitHub 横幅">
</picture>
```

图表也可以直接复制生成的 README 中相应的 `<picture>`。同时带上 `compact`、`dark` 和 `light` 版本，就能保留窄屏和深浅色切换。

<a id="metrics"></a>
## 认证与统计口径

**在 Actions 中使用上面的示例即可启用 GraphQL，无需另建 PAT。** 从旧版升级时，请把工作流的 `uses` 更新为 `os233/GitScape@stable`，保留生成步骤的 `GITHUB_TOKEN` 环境变量。若需固定版本或回退，见[自动升级说明](#updates)。

| 在线生成 `metrics` | 提交与提交仓库 | PR 和 Issue |
| --- | --- | --- |
| 已设置 `GITHUB_TOKEN` | 近 365 天 GitHub 贡献汇总，无 800 条截断 | 同一窗口内的 PR 和 Issue 贡献 |
| 未设置令牌 | 近 365 天公开提交搜索。超过 800 条仍保留提交总数，仓库数显示「未统计」 | 该账号创建的公开条目累计值 |

认证模式用一次 [GitHub GraphQL ContributionsCollection 查询](https://docs.github.com/en/graphql/reference/users#contributionscollection) 获取四个值，无需逐页下载提交。项目、获星、语言和版本动态仍通过 REST 读取。公开贡献曲线继续使用 GitHub 日历。只选静态组件或使用 `--offline` 时不会调用 API。

两种模式的统计规则不同。GitHub 计入个人贡献的提交与公开搜索命中的提交可能不同，PR 和 Issue 的时间范围也不同。切换时活跃指数可能变化。请在相同模式下比较历史数据。

### 可选的个人访问令牌

- 本地运行时可通过安全的环境变量管理工具向当前进程提供 `GITHUB_TOKEN`，再运行 `python -m gitscape --user octocat --live`。无需改 TOML。
- 如需在 Actions 中使用个人配额，在仓库的 **Settings → Secrets and variables → Actions** 创建 `GITSCAPE_PAT`，只替换生成步骤的环境变量。未设置该 Secret 时沿用默认令牌。

```yaml
env:
  GITHUB_TOKEN: ${{ secrets.GITSCAPE_PAT || github.token }}
```

建议使用仅能读取公开信息的令牌。GitHub 的贡献汇总受令牌可见范围影响，带有 `read:user` 等额外权限时可能包含非公开贡献计数。GitScape 只读取账号和四项汇总，不从 GraphQL 请求私有仓库名称，但这些数字会出现在公开图片和快照中。请勿把密钥写入 README、工作流明文或配置文件。

### 如何核对数据

打开生成目录的 `assets/rank-snapshot.json`，查看 `metrics_source`（`graphql` 或 `rest`）、`metrics_from` 和 `metrics_to`。日期按 UTC+8 算到昨天，包含起止日。REST 模式下这两个日期只约束提交及提交仓库。仓库数 `contribs` 为 0 表示确实没有统计到，`null` 表示没有完整统计。旧快照没有来源字段，离线重建时保留原有搜索口径。首次获取新数据请运行 `--live`。

在本仓库 **Actions → Check GitScape → Run workflow** 输入公开用户名，查看 `Check account and summarize public metrics` 步骤。它检查数据来源、账号、仓库数和图表，不会向该用户的主页写入任何内容。

## 常见问题

- **遇到限流**　GitScape 分开检查 REST、搜索和 GraphQL 的剩余配额。收到限流响应时按 `Retry-After` 和重置时间等待，没有指示时等 60 秒。每次 API 请求至多重试一次，单次等待超过 120 秒就停止本轮，保留已有文件。参见 [REST 限流](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api) 和 [GraphQL 限流](https://docs.github.com/en/graphql/overview/rate-limits-and-query-limits-for-the-graphql-api)。
- **认证失败或 GraphQL 返回部分数据**　检查登录名、令牌是否过期和访问权限。程序会停止更新，避免自动切换统计口径。如需匿名模式，请移除生成步骤的令牌后重新运行。
- **配置或图标找不到**　检查是否已检出主页仓库，`config` 是否从仓库根目录起写。图标放在 TOML 旁边的 `icons/` 下。路径错误或图标缺失会停止生成。
- **离线提示缺少快照**　首次为新账号生成动态组件需要联网。失败时不会用示例账号替代当前账号，重新运行 `--live` 即可刷新。
- **显示「未统计」**　请检查是否仍在使用匿名模式、旧版 Action 或旧快照。启用认证后重新在线生成。提交仓库数不参与评分。
- **主页还在用旧版本**　先确认 GitScape 的 **Update stable after checks** 已成功，再查看主页最近一次运行的 SHA 和触发时间。固定到具体 SHA 的工作流需要切换到 `@stable` 才会自动跟进。
- **发布步骤没有运行**　确认仓库名与个人登录名相同，且选择了默认分支。工作流写入受保护分支失败时，可先在本地生成，再按仓库规则通过 PR 提交。

<details>
<summary>数据口径与评分公式</summary>

### 数据口径

曲线显示截至昨天的 56 个完整日期。认证模式读取 GitHub 贡献统计中的提交总数、发生提交的不同仓库数、PR 和 Issue 贡献数。匿名模式使用公开提交搜索，按作者和 author-date 查询，按仓库 ID 与 SHA 校验分页完整性，按仓库 ID 去重。最多读取 8 页，每页 100 条，另外两次搜索用于 PR 和 Issue。

获星是账号自有公开仓库的星数之和，剔除 Fork、归档库和同名主页库。语言以该集合中标有主语言的仓库数为分母，只显示前三种。

候选仓库最多 12 个，先纳入有效置顶项目，再按最近推送或新建时间补齐。精选项目、最近动态与近期维护分数共用这批候选库。每库从最近更新的 40 个已关闭 PR、最近 20 个版本和默认分支提交中选择最新有效动态。忽略未合并 PR、机器人 PR、草稿版和机器人提交。仓库明确关闭 PR 功能时跳过 PR 查询，仍统计版本和提交。最多向前扫描 500 条提交，无法确定时停止更新。最多展示 6 个项目和 8 条动态。

### GitScape 活跃指数 v1

这是便于个人追踪的自定义分数，不代表 GitHub 官方评级或全站百分位。每项按 `权重 × min(观测值 / 目标值, 1)` 计算，保留两位小数后相加。[分项快照](./profile/assets/rank-snapshot.json) 可复核每个输入。

| 观测值 | 目标值 | 权重 |
| --- | ---: | ---: |
| 近 56 天活跃天数 | 42 | 25 |
| 近 365 天提交 | 500 | 20 |
| 公开项目获星 | 100 | 20 |
| PR 和 Issue 合计（认证近 365 天，匿名公开累计） | 80 | 15 |
| 含今天在内近 90 天有动态的候选项目 | 5 | 15 |
| 不同主语言数量 | 5 | 5 |

分档下限依次为 S 90、A 75、B 60、C 40、D 0。环形进度表示得分占 100 的比例。权重、目标与分档均可在 [data.py](./gitscape/data.py) 中调整，调整后建议同步修改版本标记和说明。

</details>

## 开发与验证

```sh
python -B -m unittest discover -s tests -v
```

模板位于 [art/profile.md](./art/profile.md)，[渲染逻辑](./gitscape/build.py) 与 [公开数据采集](./gitscape/data.py) 分开维护。主题和初版图表来自 [os233 的主页](https://github.com/os233/os233)，技术图标、组件选择和评分由 GitScape 自行实现。

<p align="center"><img src="./profile/assets/ridge.svg" width="540" alt=""></p>
