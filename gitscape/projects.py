"""Refresh the project's navigation row and recent milestones from public GitHub data."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
import re
from urllib.parse import quote, urlsplit
from urllib.error import HTTPError

from . import landscape
from .github import OPENER, api

ROOT = Path(__file__).resolve().parents[1]
FEATURED_LIMIT = 6
RECENT_LIMIT = 8
PROJECT_COMPONENTS = frozenset({"projects", "recent", "project_cards", "changelog"})
# Bound cross-repository API usage; most candidates need one commit page.
CANDIDATE_LIMIT = 12
COMMIT_PAGE_SIZE = 100
MAX_COMMIT_PAGES = 5
REPO_NAME = re.compile(r"[A-Za-z0-9_.-]+")
TZ = timezone(timedelta(hours=8))


@dataclass(frozen=True)
class Milestone:
    repo: str
    title: str
    url: str
    date: datetime


def public_repos(owner: str, rows: list[dict]) -> list[dict]:
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("GitHub did not return a repository list")
    selected = []
    for row in rows:
        name = row.get("name")
        if (not isinstance(name, str) or not REPO_NAME.fullmatch(name)
                or name in {".", ".."} or name.casefold() == owner.casefold()
                or row.get("private") is not False or row.get("fork") is not False
                or row.get("archived") is not False
                or str(row.get("full_name", "")).casefold() != f"{owner}/{name}".casefold()):
            continue
        selected.append(row)
    # Only use pushed_at to bound API work, never as a displayed milestone.
    return sorted(selected, key=lambda row: (
        max(row.get("pushed_at") or "", row.get("created_at") or ""),
        row["name"].casefold()), reverse=True)


def split_pins(names, pinned_projects):
    """Match configured pins against eligible names, preserving GitHub's spelling."""
    available = {name.casefold(): name for name in names}
    pinned = [available.pop(key) for key in map(str.casefold, pinned_projects) if key in available]
    return pinned, list(available.values())


def project_links(entries: dict) -> dict:
    """Validate configured destinations and index them by case-insensitive repository name."""
    if not isinstance(entries, dict):
        raise ValueError("Expected a project_links table")
    links = {}
    for name, entry in entries.items():
        if not isinstance(name, str) or not REPO_NAME.fullmatch(name) or name in {".", ".."}:
            raise ValueError("Invalid repository name in project_links")
        key = name.casefold()
        if key in links:
            raise ValueError("Duplicate entries in project_links")
        if not isinstance(entry, dict) or set(entry) != {"label", "url"}:
            raise ValueError(f"Expected label and url in project_links.{name}")
        label, url = entry["label"], entry["url"]
        if not isinstance(label, str) or not label.strip() or not label.isprintable():
            raise ValueError(f"Invalid label in project_links.{name}")
        try:
            target = urlsplit(url) if isinstance(url, str) else None
            valid = (target and target.scheme == "https" and target.hostname
                     and target.username is None and target.port != 0
                     and url.isprintable() and not re.search(r'[\s\\<>"]', url)
                     and re.fullmatch(r'(?:[\w-]+(?:\.[\w-]+)*\.?|\[[a-fA-F0-9:.]+\])(?::[0-9]+)?',
                                      target.netloc))
        except ValueError:  # Malformed host or port.
            valid = False
        if not valid:
            raise ValueError(f"Expected an HTTPS URL in project_links.{name}")
        links[key] = {"label": label.strip(), "url": url}
    return links


def read_public(owner: str, *, pinned_projects=()) -> tuple[list[dict], dict]:
    rows = []
    page = 1
    while True:
        batch = api(f"users/{owner}/repos?type=owner&sort=pushed&direction=desc&per_page=100&page={page}")
        if not isinstance(batch, list) or any(not isinstance(row, dict) for row in batch):
            raise ValueError("GitHub did not return a repository list")
        rows.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    feeds = {}
    repos = public_repos(owner, rows)
    by_name = {row["name"]: row for row in repos}
    pinned, others = split_pins(by_name, pinned_projects)
    for repo in (pinned + others)[:CANDIDATE_LIMIT]:
        metadata = by_name[repo]
        base = f"repos/{owner}/{repo}"
        feeds[repo] = {
            "metadata": metadata,
            # GitHub returns 404 for the pulls endpoint when the feature is disabled.
            "pulls": [] if metadata.get("has_pull_requests") is False else api(
                f"{base}/pulls?state=closed&sort=updated&direction=desc&per_page=40"
            ),
            "releases": api(f"{base}/releases?per_page=20"),
        }
        feeds[repo]["commits"] = read_commits(base, metadata["default_branch"])
        if any(not isinstance(feeds[repo][key], list)
               or any(not isinstance(row, dict) for row in feeds[repo][key])
               for key in ("pulls", "releases", "commits")):
            raise ValueError("GitHub did not return a list of records")
    return repos, feeds


def event_date(value: str) -> datetime:
    d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if d.tzinfo is None:
        raise ValueError("Missing timezone")
    return d.astimezone(TZ)


def bot(user: dict | None) -> bool:
    user = user or {}
    login = str(user.get("login", "")).casefold()
    name = str(user.get("name", "")).casefold()
    email = str(user.get("email", "")).casefold()
    return (user.get("type") == "Bot" or login.endswith("[bot]") or name.endswith("[bot]")
            or "[bot]@" in email or email == "actions@github.com")


def is_bot_commit(row: dict) -> bool:
    commit = row["commit"]
    return any(bot(user) for user in (
        row.get("author"), row.get("committer"),
        commit["author"], commit.get("committer"),
    ))


def read_commits(base: str, branch: str) -> list[dict]:
    """Find recent non-bot activity without treating a truncated history as empty."""
    history = []
    for page in range(1, MAX_COMMIT_PAGES + 1):
        try:
            batch = api(
                f"{base}/commits?sha={quote(branch, safe='')}"
                f"&per_page={COMMIT_PAGE_SIZE}&page={page}"
            )
        except HTTPError as error:
            # An empty repository has no first page; later conflicts are failures.
            if page == 1 and error.code == 409:
                return []
            raise
        if not isinstance(batch, list) or any(not isinstance(row, dict) for row in batch):
            raise ValueError("GitHub did not return a commit list")
        history.extend(batch)
        if len(batch) < COMMIT_PAGE_SIZE or any(not is_bot_commit(row) for row in batch):
            return history
    # A bot-only bounded prefix proves neither an empty repo nor no human activity.
    # Fail closed so update() cannot overwrite the last known-good README.
    raise ValueError(f"Commit history scan limit reached for {base}")


def latest(owner: str, repo: str, feeds: dict) -> Milestone | None:
    events = []
    home = f"https://github.com/{owner}/{repo}"
    for row in feeds["pulls"]:
        if not row.get("merged_at"):
            continue
        user = row.get("user") or {}
        if bot(user):
            continue
        num = row["number"]
        if type(num) is not int or num < 1:
            raise ValueError("Invalid pull request number")
        title = " ".join(row["title"].split())
        title = re.sub(r"^(?:feat|fix|docs|perf|test|build|ci|chore|refactor|style|revert)(?:\([^)]*\))?!?:\s*", "", title, count=1, flags=re.I)
        events.append(Milestone(repo, title or f"合并 PR #{num}", f"{home}/pull/{num}", event_date(row["merged_at"])))
    for row in feeds["releases"]:
        if row.get("draft") or not row.get("published_at"):
            continue
        tag = row["tag_name"]
        if not isinstance(tag, str) or not tag or tag in {".", ".."}:
            raise ValueError("Invalid release tag")
        verb = "预发布" if row.get("prerelease") else "发布"
        events.append(Milestone(repo, f"{verb} {tag}", f"{home}/releases/tag/{quote(tag, safe='')}", event_date(row["published_at"])))
    for row in feeds.get("commits", []):
        commit = row["commit"]
        if is_bot_commit(row):
            continue
        sha = row["sha"]
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{40}", sha):
            raise ValueError("Invalid commit SHA")
        title = " ".join(commit["message"].splitlines()[0].split()) if commit["message"] else ""
        title = re.sub(r"^(?:feat|fix|docs|perf|test|build|ci|chore|refactor|style|revert)(?:\([^)]*\))?!?:\s*", "", title, count=1, flags=re.I)
        # Prefer a PR/release when the timestamps are equal.
        date = event_date(commit["committer"]["date"])
        events.append(Milestone(repo, title or "更新代码", f"{home}/commit/{sha}", date))
    if not events and not feeds.get("commits") and feeds.get("metadata", {}).get("created_at"):
        events.append(Milestone(repo, "创建仓库", home, event_date(feeds["metadata"]["created_at"])))
    return max(events, key=lambda e: (e.date, "/commit/" not in e.url, e.url), default=None)


def short_text(value: str, limit: int = 76) -> str:
    value = " ".join(value.split())
    return value if len(value) <= limit else value[:limit - 1] + "…"


def digest(owner: str, feeds: dict) -> list[dict]:
    """Keep only the two visible events per project, never raw GitHub records."""
    records = []
    for repo, feed in feeds.items():
        event = latest(owner, repo, feed)
        release = latest(owner, repo, {"pulls": [], "releases": feed["releases"]})
        meta = feed["metadata"]
        records.append(dict(name=repo, language=meta["language"], description=meta["description"],
                            event=event, release=release))
    return records


def selection(records, pinned_projects=()):
    """The same featured order and public milestone list for every view."""
    names = [row["name"] for row in records]
    by_name = {row["name"]: row for row in records}
    results = {row["name"]: row["event"] for row in records}
    items = sorted((event for event in results.values() if event), key=lambda e: (
        e.date, e.repo.casefold()), reverse=True)
    order = [event.repo for event in items] + [name for name in names if results[name] is None]
    pinned, others = split_pins(order, pinned_projects)
    return [by_name[repo] for repo in (pinned + others)[:FEATURED_LIMIT]], pinned, items[:RECENT_LIMIT]


def render(config: dict, records: list[dict]) -> tuple[str, str]:
    owner = config["user"]
    featured, pinned, items = selection(records, config.get("pinned_projects", ()))
    destinations = project_links(config.get("project_links", {}))
    showcase = config.get("project_layout") == "showcase"
    links = []
    for meta in featured:
        repo = meta["name"]
        name = escape(config["names"].get(repo, repo))
        link = ""
        if repo in config["project_icons"]:
            link = f'<img src="./assets/icons/{escape(repo)}.svg" width="22" alt="">&nbsp;'
        elif motif := config.get("project_motifs", {}).get(repo.casefold()):
            link = f'<img src="./{landscape.mark_path(motif)}" width="16" height="16" alt="">&nbsp;'
        link += f'<strong><a href="https://github.com/{owner}/{escape(repo)}">{name}</a></strong>'
        if destination := destinations.get(repo.casefold()):
            link += f' · <a href="{escape(destination["url"])}">{escape(destination["label"])} ↗</a>'
        if not showcase and repo in pinned:
            link += ' <sub>置顶</sub>'
        if not showcase and meta["event"]:
            link += f' <sub>{meta["event"].date:%m/%d}</sub>'
        release = meta["release"]
        if release and not (showcase and destination):
            link += f' <sub><a href="{escape(release.url)}">{escape(release.title)}</a></sub>'
        caption = config["captions"].get(repo) or meta.get("description") or ""
        if showcase:
            subtitle = escape(short_text(caption) or meta.get("language") or "公开项目")
        else:
            detail = " · ".join(filter(None, (meta.get("language"), short_text(caption))))
            subtitle = f'<sub>{escape(detail or "公开项目")}</sub>'
        links.append(f'{link}<br>\n  {subtitle}')
    lines = []
    for event in items:
        name = escape(config["names"].get(event.repo, event.repo))
        lines.append(
            f'  <li><strong>{name}</strong> · <a href="{escape(event.url)}">'
            f'{escape(short_text(event.title))}</a> · <sub>{event.date:%Y-%m-%d}</sub></li>'
        )
    update = "<ul>\n" + "\n".join(lines) + "\n</ul>" if lines else "暂无公开项目动态。"
    nav = ('<p align="center">\n  ' + "</p>\n<p align=\"center\">\n  ".join(links) + "\n</p>"
           if links else '<p align="center">暂无公开自有项目。</p>')
    nav += f'\n<p align="center"><sub><a href="https://github.com/{owner}?tab=repositories">全部公开仓库 ↗</a></sub></p>'
    return nav, update
