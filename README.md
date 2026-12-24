<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./examples/horizon.svg">
    <img src="./examples/horizon-light.svg" width="720" alt="GitScape · 像素山水">
  </picture>
</p>

<h1 align="center">GitScape</h1>
<p align="center">输入 GitHub 用户名，生成带有像素山水、贡献曲线和项目动态的个人主页。</p>
<p align="center">
  <a href="#quickstart">本地试用</a> · <a href="#publish">自动发布</a> · <a href="#gallery">组件一览</a> ·
  <a href="./profile/README.md">完整示例</a> · <a href="https://github.com/os233/GitScape/actions/workflows/profile.yml">构建记录</a>
</p>

用 Python 3.11+ 标准库生成 Markdown 和独立 SVG。图片随仓库保存，浏览主页时无需访问外部统计服务。可以生成整页，也可以只取一张横幅或一组图表。

[![GitScape 预览，左侧为桌面浅色，右侧为 390px 窄屏深色](./examples/preview.png)](./profile/README.md)

上图来自内置 `os233` 快照。签名、技术卡片、笔记链接和项目别名是这个账号的可选配置。换成你的用户名后，默认显示你的账号、公开数据和项目，不会沿用示例作者的资料。

<a id="quickstart"></a>
## 本地试用

在终端运行下面的命令，把 **`octocat` 换成你的 GitHub 登录名**，无需填写 `@` 或网址。

```sh
git clone https://github.com/os233/GitScape.git
cd GitScape
python -m gitscape --user octocat
```

命令结束时会打印预览文件的完整路径。双击 `output/user-octocat/preview.html` 即可查看，目录名会跟随登录名变化。macOS 和 Linux 如果只有 `python3`，请用它替换命令里的 `python`。

也可以只修改 [profile.toml](./profile.toml) 的第一项 `user = "octocat"`，然后运行 `python -m gitscape`。个人资料写在 `[profiles.os233]` 上方即可，也可以把整个文件简化成这一行。不同用户使用各自的输出目录。

| 想做什么 | 在仓库根目录执行 |
| --- | --- |
| 不联网，先看内置主页 | 保持原配置，运行 `python -m gitscape --offline`，打开 `profile/preview.html` |
| 获取最新公开数据 | `python -m gitscape --user octocat --live` |
| 从上次快照重新生成 | `python -m gitscape --user octocat --offline` |
| 离线做一张横幅 | `python -m gitscape --user octocat --components banner --offline` |
| 只生成贡献图和统计 | `python -m gitscape --user octocat --components activity,metrics` |
| 自选技术卡片 | `python -m gitscape --user octocat --components banner,skills --skills python,kotlin` |

使用 `--components` 或 `--skills` 时，输出目录名带有组合后缀，以终端打印的路径为准。发布整页只需复制生成目录下的 `README.md` 和存在的 `assets/`。本地预览和缓存文件 `preview.html`、`snapshot.json` 无需上传。

<a id="publish"></a>
## 用 GitHub Actions 自动发布

**无需安装 Python，也无需手动填写用户名。** 示例从当前个人主页仓库读取所有者。它会替换根目录的 README 和同名生成图片，已有手写内容请先保存。只需要图片时可跳到[单独引用组件](#embed)。

1. 创建或打开自己的同名公开仓库，例如 `octocat/octocat`。参考 [GitHub 个人主页 README 说明](https://docs.github.com/en/account-and-profile/how-tos/profile-customization/managing-your-profile-readme)。
2. 将 [完整工作流](./examples/profile.yml) 复制到该仓库的 `.github/workflows/gitscape.yml`，提交到默认分支。无需复制 GitScape 的 Python 源码。
3. 在该仓库的 **Actions → Update my GitHub profile → Run workflow** 选择默认分支并运行。成功后，检查根目录的 README 和个人主页。
4. 后续每天 UTC 21:17（北京时间次日 05:17）定时刷新。只有内容发生变化才会提交。示例使用内置 `GITHUB_TOKEN`，要求仓库允许工作流写入内容及直接推送默认分支。

<details>
<summary>展开复制完整工作流</summary>

```yaml
name: Update my GitHub profile
on:
  workflow_dispatch:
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
        uses: os233/GitScape@6170909422bb1a31c8fa657d30bd14efa35b0ab2
        with:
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

### 集成到已有工作流

以下步骤只生成文件。通过 `steps.profile.outputs.directory` 取得当前运行器上的绝对目录，后续可以自行选择要复制的文件。

```yaml
- uses: os233/GitScape@6170909422bb1a31c8fa657d30bd14efa35b0ab2
  id: profile
  with:
    username: ${{ github.repository_owner }}
    components: banner,intro,skills,activity,projects,footer
    skills: python,javascript
  env:
    GITHUB_TOKEN: ${{ github.token }}
```

| Action 输入 | 用法 |
| --- | --- |
| `username` | 填登录名，或使用上面的仓库所有者表达式。省略时使用 Action 自带的 profile.toml |
| `components` | 可选，按逗号分隔，顺序决定布局。不填则使用账号的默认组合 |
| `skills` | 可选，按逗号分隔的技术卡片名。显式选组件时要把 `skills` 加入组件列表 |
| `live` | 默认 `auto`，提供用户名时在线生成。用 `'true'` 强制刷新，`'false'` 禁止联网。新运行器没有其他用户的快照 |

远程 Action 使用所固定版本的配置。需要自定义简介、项目别名或链接时，可在自己的 GitScape 副本修改 `profile.toml`，检出副本后用 `uses: ./` 运行。GitScape 自己的 [Check GitScape](./.github/workflows/profile.yml) 仅做检查和摘要，不向任何个人主页推送。

<a id="gallery"></a>
## 组件一览

| 组件名 | 内容 | 只使用本组件时的数据来源 |
| --- | --- | --- |
| `banner` | 像素山水横幅，自动适应用户名长度 | 本地 |
| `intro` | 默认显示账号，可选简介和 HTTPS 链接 | 本地 |
| `signature` | 三句英文动画签名，支持减少动态效果 | 本地，可选 |
| `skills` | Python、JavaScript、Kotlin、GitHub Actions 技术卡片 | 本地，可选 |
| `activity` | 56 天贡献曲线、总量、活跃天数和峰值 | GitHub 公开贡献日历 |
| `metrics` | GitScape 指数、开发统计和主要语言 | 公开日历、搜索、仓库和动态 |
| `projects` | 最多 6 个项目，带语言、简介及发布链接 | 自有公开仓库与动态 |
| `recent` | 折叠展示最近 8 条项目动态和数据说明 | 自有公开仓库与动态 |
| `footer` | 像素山脊与可选文案 | 本地 |

<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="./profile/assets/signature-static.svg">
    <source media="(prefers-color-scheme: dark)" srcset="./profile/assets/signature-dark.svg">
    <img width="360" alt="动态签名预览" src="./profile/assets/signature-light.svg">
  </picture>
</p>
<p align="center">
  <img src="./profile/assets/icons/python.svg" width="148" alt="Python">
  <img src="./profile/assets/icons/javascript.svg" width="148" alt="JavaScript">
  <img src="./profile/assets/icons/kotlin.svg" width="148" alt="Kotlin">
  <img src="./profile/assets/icons/githubactions.svg" width="148" alt="GitHub Actions">
</p>

### 自定义组合

下面是一份可独立使用的 `profile.toml`。数组顺序就是展示顺序。去掉不想显示的组件即可。

```toml
user = "octocat"
components = ["banner", "intro", "skills", "projects", "activity", "footer"]
intro = "写程序，也画小图标。"
link_title = "我的博客 ↗"
link_url = "https://example.org/"
skills = ["python", "javascript", "kotlin", "githubactions"]
footer_text = "See you on GitHub."

[names]
Hello-World = "Hello World"

[captions]
Hello-World = "我的第一个项目"
```

只想给某个账号应用配置时，把选项放在 `[profiles.小写登录名]` 表下，子表也要加此前缀。项目图标可以放入 `art/icons/仓库名.svg`，并在对应账号的配置中加入 `project_icons = ["仓库名"]`。技术卡片来自 `art/skills/`，名称使用 SVG 文件名去掉扩展名后的部分。

<a id="embed"></a>
### 单独引用组件

保留手写 README 时，将生成的 `assets/horizon.svg` 和 `assets/horizon-light.svg` 复制到自己的 `assets/`，然后插入以下片段。

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/horizon.svg">
  <img src="./assets/horizon-light.svg" width="720" alt="我的 GitHub 横幅">
</picture>
```

图表也可以直接复制生成的 README 中相应的 `<picture>`。同时带上 `compact`、`dark` 和 `light` 版本，就能保留窄屏和深浅色切换。

## 常见问题

- **遇到 HTTP 403 或 429**　先检查 API 配额。共享网络下匿名请求可能很快耗尽，优先用上面的 Actions 示例。本地可通过环境变量 `GITHUB_TOKEN` 提供公开数据读取凭据，切勿写入 TOML 或提交到仓库。
- **离线提示缺少快照**　首次为新账号生成动态组件需要联网。失败时不会用示例账号替代当前账号，重新运行 `--live` 即可刷新。
- **显示「未统计」**　近一年提交超过 800 条时，保留搜索返回的总数，并跳过需要完整分页才能去重的提交仓库数。这一项不参与评分。
- **发布步骤没有运行**　确认仓库名与个人登录名相同，且选择了默认分支。工作流写入受保护分支失败时，可先在本地生成，再按仓库规则通过 PR 提交。

<details>
<summary>数据口径与评分公式</summary>

### 数据口径

日期按北京时间确定。贡献曲线取公开日历截至昨天的 56 个完整日期。提交数由 GitHub 公开提交搜索按作者和 author-date 日期范围计算，窗口为昨天往前共 365 天，按仓库 ID 和 SHA 去重，提交仓库按仓库 ID 去重。超过 800 条时只保留搜索总数，仓库数在 JSON 中记录为 null。日历包含多种类型的活动，和搜索索引覆盖的提交范围不同。

PR 和 Issue 分别累计账号创建的公开条目。获星是账号自有公开仓库的星数之和，剔除 Fork、归档库和同名主页库。语言以该集合中标有主语言的仓库数为分母，只显示前三种。

精选项目取最近推送或新建的 12 个自有公开候选库。每库从最近更新的 40 个已关闭 PR、最近 20 个版本和默认分支提交中选择最新有效动态。忽略未合并 PR、机器人 PR、草稿版和机器人提交。最多向前扫描 500 条提交，无法确定时停止更新。最多展示 6 个项目和 8 条动态。

### GitScape 活跃指数 v1

这是便于个人追踪的自定义分数，不代表 GitHub 官方评级或全站百分位。每项按 `权重 × min(观测值 / 目标值, 1)` 计算，保留两位小数后相加。[分项快照](./profile/assets/rank-snapshot.json) 可复核每个输入。

| 观测值 | 目标值 | 权重 |
| --- | ---: | ---: |
| 近 56 天活跃天数 | 42 | 25 |
| 近 365 天提交 | 500 | 20 |
| 公开项目获星 | 100 | 20 |
| 公开 PR 和 Issue 合计 | 80 | 15 |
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
