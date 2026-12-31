<!-- component:banner -->
<p align="center">
  <picture>
    <source media="(max-width: 560px) and (prefers-color-scheme: dark)" srcset="./assets/horizon-compact-dark.svg">
    <source media="(max-width: 560px)" srcset="./assets/horizon-compact-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="./assets/horizon.svg">
    <img src="./assets/horizon-light.svg" width="720" alt="{{user}}">
  </picture>
</p>

<!-- component:signature -->
<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="./assets/signature-static.svg">
    <source media="(prefers-color-scheme: dark)" srcset="./assets/signature-dark.svg">
    <img width="360" alt="{{signature_alt}}" src="./assets/signature-light.svg">
  </picture>
</p>

<!-- component:intro -->
{{intro}}

<!-- component:waypoints -->
{{waypoints}}

<!-- component:skills -->
<p align="center">
{{skills}}
</p>

<!-- component:activity -->
{{activity_heading}}

<p align="center">
  <picture>
    <source media="(max-width: 560px) and (prefers-color-scheme: dark)" srcset="./assets/activity-compact-dark.svg">
    <source media="(max-width: 560px)" srcset="./assets/activity-compact-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="./assets/activity-dark.svg">
    <img width="720" alt="{{activity_alt}}" src="./assets/activity-light.svg">
  </picture>
</p>

<!-- component:metrics -->
{{metrics_heading}}

<p align="center">
  <picture>
    <source media="(max-width: 560px) and (prefers-color-scheme: dark)" srcset="./assets/metrics-compact-dark.svg">
    <source media="(max-width: 560px)" srcset="./assets/metrics-compact-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="./assets/metrics-dark.svg">
    <img width="720" alt="{{metrics_alt}}" src="./assets/metrics-light.svg">
  </picture>
</p>

<p align="center"><sub>GitScape 活跃指数 · <a href="./assets/rank-snapshot.json">查看分项得分</a></sub></p>

<!-- component:projects -->
{{projects_heading}}

{{nav}}

<!-- component:recent -->
<details>
<summary>最近在折腾 · 数据说明</summary>

{{recent}}

{{date}} 更新。开发动态显示截至昨天的 56 天公开可见贡献，包含 GitHub 计入日历的各类活动。{{metrics_description}}获星与语言按自有公开非归档仓库统计，排除 Fork 与主页，语言按有主语言的仓库数取前三。

GitScape 指数衡量近期活跃和公开项目参与情况。满分 100，活跃天数 25、提交 20、获星 20、PR 与 Issue 15、近期维护 15、语言数量 5。该分数仅供个人参考，与 GitHub 官方无关。

候选仓库最多 12 个，先纳入置顶项目，再按最近推送或新建时间补齐。精选项目最多展示 6 个，置顶后按有效动态补位。最近动态按时间倒序展示，最多 8 条。每库比较最近更新的 40 个已关闭 PR 中的人工合并、20 个版本中的公开发布和默认分支的人工提交，每库至多扫描 500 条提交。

<p>{{stats_link}}<a href="https://github.com/users/{{user}}/contributions">贡献日历</a></p>

</details>

<!-- component:project_cards -->
{{project_cards_heading}}

{{project_cards}}

<!-- component:changelog -->
{{changelog_heading}}

{{changelog}}

<!-- component:stack_wall -->
{{stack_wall_heading}}

{{stack_wall}}

<!-- component:social -->
{{social_heading}}

{{social}}

<!-- component:status -->
{{status_heading}}

{{status}}

<!-- component:footer -->
<p align="center">
  <img src="./assets/ridge.svg" width="540" alt="">{{footer_text}}
</p>
