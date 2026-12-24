"""Render from a public snapshot, without network or third-party libraries."""
from datetime import date
from html import escape
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from xml.etree import ElementTree

from . import charts, data, projects

ART = projects.ROOT / "art"
USER = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?")


def read_event(owner, name, raw):
    if raw is None:
        return None
    home = f"https://github.com/{owner}/{name}"
    if (raw["repo"] != name or not (raw["url"] == home or raw["url"].startswith(home + "/"))):
        raise ValueError("Unexpected project event URL")
    return projects.Milestone(name, raw["title"], raw["url"], projects.event_date(raw["date"]))


def render(config, snapshot):
    user = config["user"]
    if not USER.fullmatch(user) or snapshot["user"] != user:
        raise ValueError("Account mismatch; refresh with --live")
    today = date.fromisoformat(snapshot["date"])
    days = {date.fromisoformat(d): n for d, n in snapshot["days"].items()}
    counts = [snapshot[k] for k in ("prs", "issues", "stars", "commits", "contribs")]
    if any(type(n) is not int or n < 0 for n in [*days.values(), *counts]):
        raise ValueError("Invalid public statistic")
    weeks, active = charts.summarize(days, today)
    stats = data.score(snapshot, active)
    records = []
    for item in snapshot["projects"]:
        name = item["name"]
        if not projects.REPO_NAME.fullmatch(name) or name in {".", ".."}:
            raise ValueError("Invalid repository name")
        records.append(item | {key: read_event(user, name, item[key]) for key in ("event", "release")})
    nav, recent = projects.render(config, records)
    intro = escape(config["intro"])
    url = config.get("link_url")
    if url:
        if urlsplit(url).scheme != "https" or not urlsplit(url).hostname:
            raise ValueError("Expected an HTTPS link")
        intro += f' · <a href="{escape(url)}">{escape(config["link_title"])}</a>'
    fields = dict(date=today.isoformat(), user=user, nav=nav, recent=recent,
                  intro=f'<p align="center">{intro}</p>')
    template = (ART / "profile.md").read_text(encoding="utf-8")
    readme = re.sub(r"\{\{(\w+)\}\}", lambda m: fields[m[1]], template)
    result = {"README.md": readme, "preview.html": preview(user, readme),
              "snapshot.json": serialize(snapshot), "assets/rank-snapshot.json": serialize(stats)}
    for source in ART.rglob("*.svg"):
        path = source.relative_to(ART).as_posix().replace("skills/", "icons/")
        markup = source.read_text(encoding="utf-8")
        if "{{user}}" in markup:
            length = min(310, len(user) * 38)
            markup = markup.replace("{{user}}", user).replace("M241 107", f"M{51 + length} 107")
            markup = markup.replace('letter-spacing="-4"',
                                    f'textLength="{length}" lengthAdjust="spacingAndGlyphs"')
        result[f"assets/{path}"] = markup
    repos = [{"language": lang} for lang in snapshot["languages"]]
    for mode in charts.COLORS:
        for compact in (False, True):
            suffix = ("compact-" if compact else "") + mode + ".svg"
            result["assets/activity-" + suffix] = charts.activity_graph(days, weeks, mode, compact)
            result["assets/metrics-" + suffix] = charts.metric_cards(repos, stats, mode, compact)
    for path, content in result.items():
        if path.endswith(".svg"):
            ElementTree.fromstring(content)
    for ref in re.findall(r'(?:src|srcset)="([^"]+)"', readme):
        if not ref.startswith("./assets/") or ref[2:] not in result:
            raise ValueError(f"Missing or external asset: {ref}")
    return result


def serialize(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def preview(user, readme):
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; style-src 'unsafe-inline'">
<title>{user} · GitScape</title>
<style>
:root{{color-scheme:light dark;--bg:#fff;--fg:#1f2328;--line:#d9dfe5;--link:#0969da}}
@media(prefers-color-scheme:dark){{:root{{--bg:#0d1117;--fg:#e6edf3;--line:#30363d;--link:#79b9ff}}}}
body{{margin:32px auto;padding:0 16px;max-width:744px;background:var(--bg);color:var(--fg);
font:16px/1.55 system-ui,sans-serif;overflow-wrap:anywhere}}
img{{max-width:100%;height:auto;vertical-align:middle}}a{{color:var(--link);text-decoration:none}}
a:hover{{text-decoration:underline}}h2{{border-bottom:1px solid var(--line);padding:0 0 9px;font-size:22px;margin-top:28px}}
summary{{cursor:pointer}}details{{margin:28px 0;font-size:14px}}sub{{font-size:13px;vertical-align:baseline}}
</style></head><body>
{readme}
</body></html>
"""


def write_profile(target: Path, files: dict[str, str]):
    """Stage all bytes before replacing generated files. Never clear a user's directory."""
    if target.is_symlink() or (target.exists() and any(target.iterdir()) and not (target / "snapshot.json").is_file()):
        raise ValueError(f"Refusing to overwrite unrelated output: {target}")
    with TemporaryDirectory(dir=target.parent, prefix=".build-") as directory:
        stage = Path(directory)
        for name, content in files.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
        for name in files:
            dest = target / name
            if not dest.resolve().is_relative_to(target.resolve()):
                raise ValueError("Output path escapes profile directory")
        for name in files:
            dest = target / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            (stage / name).replace(dest)
