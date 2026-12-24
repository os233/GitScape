# GitScape

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./profile/assets/horizon.svg">
    <img src="./profile/assets/horizon-light.svg" width="720" alt="os233 山水主题">
  </picture>
</p>

用 Python 标准库把公开数据和本地 SVG 生成为 GitHub 个人主页。内置 [os233 示例](./profile/README.md)，支持深浅色、窄屏图表和减少动态效果。

## 本地运行

需要 Python 3.11 或更高版本。随附快照可离线生成，无需安装包。Windows PowerShell 中运行以下命令。

```powershell
Set-Location D:\project\GitScape
python -m gitscape
Start-Process .\profile\preview.html
python -m unittest discover -s tests -v
```

使用 `python -m gitscape --live` 刷新公开数据。匿名 API 配额可能不足，可用环境变量 `GITHUB_TOKEN` 提供仅访问公开信息的凭据。令牌只发往 api.github.com，不写入配置或快照。日历使用未登录的 GitHub 公开页面。抓取失败、日期缺失、搜索不完整或分页重复会中止生成并返回非零状态，保留上次成功结果。

## 文件与使用边界

- [profile.toml](./profile.toml) 配置用户名、简介、链接、项目别名和简介覆盖。更换用户后先运行一次 `--live`，同步更新个人链接与项目映射。
- [art/](./art/) 包含山水横幅、动静态签名、山脊页脚、项目图标和主页模板。四个技术卡片的像素插画在 [art/skills](./art/skills/)，分别是小蛇、浏览器、手机与工作流。添加卡片时同步修改模板。
- [gitscape/](./gitscape/) 负责公开数据采集、项目筛选、评分与渲染。数据只从 GitHub 获取，图像使用本地 SVG，无外部字体与图片请求。
- [profile/](./profile/) 是生成目录，预览可直接打开 [preview.html](./profile/preview.html)。GitHub 展示所需文件为其中的 README.md 和 assets/。snapshot.json 保存离线重建所需的公开摘要，避免在此目录手改生成文件。
- [action.yml](./action.yml) 提供本地组合 Action，默认离线，`live: 'true'` 可刷新公开数据。输出 `directory` 指向运行器中的 profile/。配套工作流在 PR 上离线验证，手动或每日北京时间 05:00 运行时额外刷新并写入任务摘要。工作流只有读取权限，不提交或推送，运行器退出后不会持久化新快照。

## 数据口径

日期按北京时间确定。贡献曲线取公开日历截至昨天的 56 个完整日期。提交数由 GitHub 公开提交搜索按作者和 author-date 日期范围计算，窗口为昨天往前共 365 天，按仓库 ID 和 SHA 去重，提交仓库按仓库 ID 去重。搜索超过 1000 条时按日期二分，单日超过 1000 条会中止。日历包含多种类型的活动，和搜索索引覆盖的提交范围不同。

PR 和 Issue 分别累计账号创建的公开条目。获星是账号自有公开仓库的星数之和，剔除 Fork、归档库和同名主页库。语言以该集合中标有主语言的仓库数为分母，只显示前三种。

精选项目取最近推送或新建的 12 个自有公开候选库。每库从最近更新的 40 个已关闭 PR、最近 20 个版本和默认分支提交中选择最新有效动态。忽略未合并 PR、机器人 PR、草稿版和机器人提交。最多向前扫描 500 条提交，无法确定时停止更新。最多展示 6 个项目和 8 条动态。

## GitScape 活跃指数 v1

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

## 来源

山水主题、签名、页脚、三个项目图标、图表绘制与动态筛选逻辑从 [os233 的主页仓库](https://github.com/os233/os233) 迁入并适配。基线目录树为 `21c312bfdf5983b052c5fd1435504b8230f35768`。本项目重新绘制技术图标，独立实现公开提交搜索、统计汇总与评分。未迁入旧外部评级快照、第三方图标或主页未引用的装饰资源。
