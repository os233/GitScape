<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./examples/horizon.svg">
    <img src="./examples/horizon-light.svg" width="720" alt="GitScape · 像素山水">
  </picture>
</p>

<h1 align="center">GitScape</h1>
<p align="center">输入 GitHub 用户名，生成带有像素山水、贡献曲线和项目动态的个人主页。</p>
<p align="center">
  <a href="#quickstart">本地试用</a> · <a href="#publish">自动发布</a> · <a href="#gallery">组件一览</a> · <a href="#metrics">认证与统计</a> ·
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
| 置顶两个项目，其余自动补位 | `python -m gitscape --user octocat --pinned-projects Hello-World,Spoon-Knife --live` |
| 自选技术卡片 | `python -m gitscape --user octocat --components banner,skills --skills python,kotlin` |

使用 `--components`、`--skills` 或 `--pinned-projects` 时，输出目录名带有组合后缀，以终端打印的路径为准。发布整页只需复制生成目录下的 `README.md` 和存在的 `assets/`。本地预览和缓存文件 `preview.html`、`snapshot.json` 无需上传。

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
        uses: os233/GitScape@f41cc6ee6ad0f7e5b73ed49a708420fb204c5bdf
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
- uses: os233/GitScape@f41cc6ee6ad0f7e5b73ed49a708420fb204c5bdf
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
| `username` | 填登录名，或使用上面的仓库所有者表达式。省略时使用 Action 自带的 profile.toml |
| `components` | 可选，按逗号分隔，顺序决定布局。不填则使用账号的默认组合 |
| `skills` | 可选，按逗号分隔的技术卡片名。显式选组件时要把 `skills` 加入组件列表 |
| `pinned_projects` | 可选，用英文逗号分隔最多 6 个仓库名。[置顶与补位规则](#featured) |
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
| `metrics` | GitScape 指数、开发统计和主要语言 | 公开日历、GraphQL 或 REST 搜索、仓库和动态 |
| `projects` | 最多 6 个项目，支持置顶、自动补位、图标、简介和发布链接 | 自有公开仓库与动态 |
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

<a id="featured"></a>
### 精选项目与自动补位

[![精选项目的浅色和深色预览，GitScape 与 HuanMeow 置顶，其余四项自动补位](./examples/projects.png)](./profile/README.md#精选项目)

只想自动展示最近更新的项目，保留默认配置即可。要固定顺序，在工作流生成步骤的 `with` 中加入 `pinned_projects: Hello-World,Spoon-Knife`，或在本地按下方 TOML 示例配置。命令行和 Action 的显式列表会覆盖文件里的置顶顺序。

- 只填仓库名，省略用户名和 URL。按填写顺序展示，匹配时忽略大小写。重复名称或超过 6 项会在联网前报错。
- 仅展示自己的公开仓库。不存在、私有、已归档、Fork 和同名主页仓库都会跳过，不占位置。
- 有效置顶项目先入选，空位按最新有效动态补齐，最后才选没有动态的仓库。合格项目不足 6 个时按实际数量显示。最近动态独立按时间倒序排列。
- 离线生成只能从已有快照中选择项目。新置顶的仓库没出现时，带上相同的置顶参数运行一次 `--live`。

图标和简介按账号配置。示例里的 11 个仓库都配有本地像素图标和中文简介。未配置图标的仓库显示文字链接，未配置简介时使用仓库描述。

### 自定义组合

下面是一份可独立使用的 `profile.toml`。数组顺序就是展示顺序。去掉不想显示的组件即可。

```toml
user = "octocat"
components = ["banner", "intro", "skills", "projects", "activity", "footer"]
intro = "写程序，也画小图标。"
link_title = "我的博客 ↗"
link_url = "https://example.org/"
skills = ["python", "javascript", "kotlin", "githubactions"]
pinned_projects = ["Hello-World", "Spoon-Knife"]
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

<a id="metrics"></a>
## 认证与统计口径

**在 Actions 中使用上面的示例即可启用 GraphQL，无需另建 PAT。** 从旧版升级时，请把工作流的 `uses` 更新为 `os233/GitScape@f41cc6ee6ad0f7e5b73ed49a708420fb204c5bdf`，保留生成步骤的 `GITHUB_TOKEN` 环境变量。只改 GitScape 仓库不会改变已固定旧提交的主页。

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
- **离线提示缺少快照**　首次为新账号生成动态组件需要联网。失败时不会用示例账号替代当前账号，重新运行 `--live` 即可刷新。
- **显示「未统计」**　请检查是否仍在使用匿名模式、旧版 Action 或旧快照。启用认证后重新在线生成。提交仓库数不参与评分。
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
