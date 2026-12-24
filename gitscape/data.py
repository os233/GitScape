"""Collect aggregate public profile inputs and calculate GitScape's index."""
from dataclasses import asdict
from datetime import date, datetime, timedelta
from urllib.parse import urlencode
from urllib.request import Request

from . import charts, projects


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
    """Split windows over GitHub's search limit; reject partial or drifting pages."""
    query = f"author:{user} author-date:{start}..{end}"
    first = search("commits", query)
    total = first["total_count"]
    if total > 1000:
        if start == end:
            raise ValueError("Over 1000 commits in one day")
        middle = start + (end - start) // 2
        a, left = commits(user, start, middle)
        b, right = commits(user, middle + timedelta(days=1), end)
        if a + b != total:
            raise ValueError("GitHub search changed during collection")
        return total, left | right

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


def collect(user):
    today = datetime.now(projects.TZ).date()
    print("Reading public contribution calendar...", flush=True)
    days = calendar(user, today)
    print("Counting public commits, PRs and issues...", flush=True)
    count, touched = commits(user, today - timedelta(days=365), today - timedelta(days=1))
    prs, issues = [search("issues", f"author:{user} is:{kind}", size=1)["total_count"]
                   for kind in ("pr", "issue")]
    print("Reading repositories and public milestones...", flush=True)
    repos, feeds = projects.read_public(user)
    records = projects.digest(user, feeds)
    for row in records:
        for key in ("event", "release"):
            event = row[key]
            if event:
                row[key] = asdict(event) | {"date": event.date.isoformat()}
    return dict(user=user, date=today.isoformat(), days=days, commits=count, contribs=len(touched),
                prs=prs, issues=issues, stars=sum(r["stargazers_count"] for r in repos),
                languages=[r["language"] for r in repos if r["language"]], projects=records)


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
    return {key: data[key] for key in ("date", "user", "stars", "commits", "contribs", "prs", "issues")} | {
        "source": "GitScape v1", "rank": grade, "score": total,
        "ring": round(total / 100, 4), "breakdown": details}
