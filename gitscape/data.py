"""Collect aggregate public profile inputs and calculate GitScape's index."""
from dataclasses import asdict
from datetime import date, datetime, time, timedelta
import os
from urllib.parse import urlencode
from urllib.request import Request

from . import charts, projects
from .github import GitHubError


def calendar(user, today):
    req = Request(f"https://github.com/users/{user}/contributions",
                  headers={"User-Agent": "GitScape", "Accept-Language": "en-US"})
    doc = charts.Calendar()
    with projects.OPENER.open(req, timeout=25) as response:
        doc.feed(response.read(2_000_000).decode("utf-8"))
    doc.close()
    counts = doc.counts()
    charts.summarize(counts, today)
    return {d.isoformat(): n for d, n in sorted(counts.items())
            if today - timedelta(days=56) <= d < today}


def search(kind, query, page=1, size=100):
    params = urlencode(dict(q=query + " is:public", per_page=size, page=page))
    result = projects.api(f"search/{kind}?{params}")
    if result["incomplete_results"] or type(result["total_count"]) is not int or result["total_count"] < 0:
        raise ValueError(f"Incomplete GitHub search: {query}")
    return result


def commits(user, start, end):
    """Keep the total when full enumeration would exceed the search budget."""
    query = f"author:{user} author-date:{start}..{end}"
    first = search("commits", query)
    total = first["total_count"]
    # Reserve two search requests for PRs and issues. Partial pages cannot
    # establish the exact number of distinct repositories.
    if total > 800:
        return total, None

    seen = set()
    for page in range(1, (total + 99) // 100 + 1):
        result = first if page == 1 else search("commits", query, page)
        if result["total_count"] != total:
            raise ValueError("GitHub search changed during pagination")
        for match in result["items"]:
            repo = match["repository"]
            if repo["private"] is not False:
                raise ValueError("Non-public commit returned")
            seen.add((repo["id"], match["sha"]))
    if len(seen) != total:
        raise ValueError(f"Missing or duplicate commits: {len(seen)} of {total}")
    return total, {repo for repo, sha in seen}


CONTRIBUTIONS = """
query GitScape($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    login
    contributionsCollection(from: $from, to: $to) {
      commits: totalCommitContributions
      contribs: totalRepositoriesWithContributedCommits
      prs: totalPullRequestContributions
      issues: totalIssueContributions
    }
  }
}
"""


def contribution_metrics(user, start, end):
    variables = {"login": user,
                 "from": datetime.combine(start, time.min, projects.TZ).isoformat(),
                 "to": datetime.combine(end, time(23, 59, 59), projects.TZ).isoformat()}
    response = projects.api("graphql", body={"query": CONTRIBUTIONS, "variables": variables})
    account = (response.get("data") or {}).get("user")
    if not account or account["login"].casefold() != user.casefold():
        raise GitHubError("Missing or mismatched GitHub account")
    collection = account.get("contributionsCollection")
    fields = ("commits", "contribs", "prs", "issues")
    if not collection or any(type(collection.get(k)) is not int or collection[k] < 0 for k in fields):
        raise GitHubError("Incomplete GitHub contribution totals")
    return {key: collection[key] for key in fields}


def metrics(user, today):
    start = today - timedelta(days=365)
    end = today - timedelta(days=1)
    if os.getenv("GITHUB_TOKEN"):
        print("Reading 365-day contribution totals from GitHub GraphQL...", flush=True)
        values = contribution_metrics(user, start, end)
        source = "graphql"
    else:
        print("Counting public commits, PRs and issues via anonymous REST search...", flush=True)
        count, touched = commits(user, start, end)
        values = dict(commits=count, contribs=None if touched is None else len(touched))
        for kind in ("pr", "issue"):
            values[kind + "s"] = search("issues", f"author:{user} is:{kind}", size=1)["total_count"]
        source = "rest"
    return dict(values, metrics_source=source, metrics_from=start.isoformat(), metrics_to=end.isoformat())


def collect(user, components=("metrics",), *, pinned_projects=()):
    today = datetime.now(projects.TZ).date()
    result = dict(user=user, date=today.isoformat())
    if "activity" in components or "metrics" in components:
        print("Reading public contribution calendar...", flush=True)
        result["days"] = calendar(user, today)
    if "metrics" in components:
        result.update(metrics(user, today))
    if (projects.PROJECT_COMPONENTS | {"metrics"}).intersection(components):
        print("Reading repositories and public milestones...", flush=True)
        repos, feeds = projects.read_public(user, pinned_projects=pinned_projects)
        records = projects.digest(user, feeds)
        for row in records:
            for key in ("event", "release"):
                event = row[key]
                if event:
                    row[key] = asdict(event) | {"date": event.date.isoformat()}
        result["projects"] = records
        if "metrics" in components:
            result["stars"] = sum(r["stargazers_count"] for r in repos)
            result["languages"] = [r["language"] for r in repos if r["language"]]
    return result


def score(data, active):
    today = date.fromisoformat(data["date"])
    maintained = sum(0 <= (today - projects.event_date(row["event"]["date"]).date()).days < 90
                     for row in data["projects"] if row["event"])
    factors = {
        "active_days": (active, 42, 25),
        "commits": (data["commits"], 500, 20),
        "stars": (data["stars"], 100, 20),
        "prs_and_issues": (data["prs"] + data["issues"], 80, 15),
        "maintained": (maintained, 5, 15),
        "languages": (len(set(data["languages"])), 5, 5),
    }
    details = {key: dict(value=value, target=target, weight=weight,
                         points=round(weight * min(value / target, 1), 2))
               for key, (value, target, weight) in factors.items()}
    total = round(sum(item["points"] for item in details.values()), 2)
    grade = next(label for minimum, label in [(90, "S"), (75, "A"), (60, "B"), (40, "C"), (0, "D")]
                 if total >= minimum)
    fields = ("date", "user", "stars", "commits", "contribs", "prs", "issues")
    if "metrics_source" in data:
        fields += ("metrics_source", "metrics_from", "metrics_to")
    return {key: data[key] for key in fields} | {
        "source": "GitScape v1", "rank": grade, "score": total,
        "ring": round(total / 100, 4), "breakdown": details}
