"""Render from a public snapshot, without network or third-party libraries."""
from base64 import b64encode
from datetime import date
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from xml.etree import ElementTree

from . import charts, components, data, landscape, projects, settings, skills
from .settings import ART

ElementTree.register_namespace("", "http://www.w3.org/2000/svg")


def read_event(owner, name, raw):
    if raw is None:
        return None
    home = f"https://github.com/{owner}/{name}"
    if (raw["repo"] != name or not (raw["url"] == home or raw["url"].startswith(home + "/"))):
        raise ValueError("Unexpected project event URL")
    return projects.Milestone(name, raw["title"], raw["url"], projects.event_date(raw["date"]))


def add_charts(files, snapshot, selected):
    today = date.fromisoformat(snapshot["date"])
    days = {date.fromisoformat(d): n for d, n in snapshot["days"].items()}
    counts = []
    if "metrics" in selected:
        counts = [snapshot[k] for k in ("prs", "issues", "stars", "commits")]
        if snapshot["contribs"] is not None:
            counts.append(snapshot["contribs"])
    if any(type(n) is not int or n < 0 for n in [*days.values(), *counts]):
        raise ValueError("Invalid public statistic")
    weeks, active = charts.summarize(days, today)
    if "metrics" in selected:
        stats = data.score(snapshot, active)
        files["assets/rank-snapshot.json"] = serialize(stats)
        repos = [{"language": lang} for lang in snapshot["languages"]]
    for mode in charts.COLORS:
        for compact in (False, True):
            suffix = ("compact-" if compact else "") + mode + ".svg"
            if "activity" in selected:
                files["assets/activity-" + suffix] = charts.activity_graph(days, weeks, mode, compact)
            if "metrics" in selected:
                files["assets/metrics-" + suffix] = charts.metric_cards(repos, stats, mode, compact)


def project_records(config, snapshot):
    records = []
    for item in snapshot["projects"]:
        name = item["name"]
        if not projects.REPO_NAME.fullmatch(name) or name in {".", ".."}:
            raise ValueError("Invalid repository name")
        records.append(item | {key: read_event(config["user"], name, item[key]) for key in ("event", "release")})
    return records


def project_blocks(config, snapshot):
    return projects.render(config, project_records(config, snapshot))


def banner(markup, user):
    length = min(310, len(user) * 38)
    size = min(70, max(14, round(length / len(user) * 1.85)))
    return (markup.replace("{{user}}", user).replace("M241 107", f"M{51 + length} 107")
            .replace('font-size="70"', f'font-size="{size}"')
            .replace('letter-spacing="-4"', f'textLength="{length}" lengthAdjust="spacingAndGlyphs"'))


def signature(lines):
    """Position three 19px monospace lines and clip the animation one character at a time."""
    values = {"title": escape(" ".join(lines))}
    for i, line in enumerate(lines):
        width = len(line) * 11.45 + 2
        values[f"line{i}"] = escape(line)
        values[f"x{i}"] = f"{(340 - width) / 2:.1f}"
        values[f"width{i}"] = f"{width:.1f}"
        values[f"steps{i}"] = str(len(line))
    template = (ART / "signature.svg").read_text(encoding="utf-8")
    files = {}
    for mode, colors in charts.COLORS.items():
        values["ink"] = colors[2]
        files[f"assets/signature-{mode}.svg"] = re.sub(r"\{\{(\w+)\}\}", lambda m: values[m[1]], template)
    static = (ART / "signature-static.svg").read_text(encoding="utf-8")
    files["assets/signature-static.svg"] = static.replace("{{line0}}", values["line0"])
    return files


def skill_card(files, key):
    """Stack the built-in icon and labels without shrinking them on small phones."""
    path = f"assets/icons/{key}.svg"
    card = ElementTree.fromstring(files[path])
    title = escape(card.findtext("{*}title"))
    image = f'<img src="./{path}" alt="{title}">'
    icon = card.find("{*}g")
    labels = card.findall("{*}text")
    if card.get("viewBox") != "0 0 148 54" or icon is None or len(labels) != 2:
        return f'  <img src="./{path}" width="148" alt="{title}">'

    # GitHub leaves 238 px of content at 320 px. Two cards and a space fit.
    card.attrib.update(width="112", height="80", viewBox="0 0 112 80")
    icon.set("transform", "translate(40 7) scale(2)")
    for shape in card.findall("{*}path"):
        if shape.get("class") == "plate":
            shape.set("d", "M6 3H106V5H110V75H106V77H6V75H2V5H6z")
    for label, y in zip(labels, ("53", "70")):
        label.attrib.update(x="56", y=y)
        label.set("text-anchor", "middle")
    compact = f"assets/skills-compact/{key}.svg"
    files[compact] = ElementTree.tostring(card, encoding="unicode") + "\n"
    # Use each SVG's intrinsic width. A fixed img width overrides the selected source.
    return (f'  <picture><source media="(max-width: 389px)" srcset="./{compact}">'
            f'{image}</picture>')


def render(config, snapshot, *, icon_dir=ART / "icons"):
    config = settings.resolve(config, icon_dir=icon_dir)
    user = config["user"]
    if snapshot["user"] != user:
        raise ValueError("Account mismatch; refresh with --live")
    selected = config["components"]
    result = {"snapshot.json": serialize(snapshot)}
    fields = {"user": user, "date": snapshot.get("date", ""), "stats_link": "", "footer_text": ""}
    fields["metrics_description"] = "提交与贡献仓库按近 365 天公开提交搜索结果统计，PR 与 Issue 按此账号创建的公开条目累计。"
    if snapshot.get("metrics_source") == "graphql":
        fields["metrics_description"] = "提交、提交仓库、PR 与 Issue 均按 GitHub GraphQL 截至昨天的近 365 天贡献统计。"
    if "metrics" in selected or "activity" in selected:
        add_charts(result, snapshot, selected)
    if "metrics" in selected:
        fields["stats_link"] = '<a href="./assets/rank-snapshot.json">统计快照</a> · '
    if projects.PROJECT_COMPONENTS.intersection(selected):
        records = project_records(config, snapshot)
        if {"projects", "recent"}.intersection(selected):
            fields["nav"], fields["recent"] = projects.render(config, records)
        if "project_cards" in selected:
            fields["project_cards"] = components.project_cards(result, config, records)
        if "changelog" in selected:
            fields["changelog"] = components.changelog(result, config, records, snapshot.get("date", ""))
    if "social" in selected:
        fields["social"] = components.social(result, config)
    if "status" in selected:
        fields["status"] = components.status(result, config)
    if "intro" in selected:
        intro = escape(config.get("intro", f"@{user}"))
        url = config.get("link_url")
        if url:
            if urlsplit(url).scheme != "https" or not urlsplit(url).hostname:
                raise ValueError("Expected an HTTPS link")
            intro += f' · <a href="{escape(url)}">{escape(config.get("link_title", url))}</a>'
        fields["intro"] = f'<p align="center">{intro}</p>'
    if config.get("footer_text"):
        fields["footer_text"] = '<br>\n  <sub>' + escape(config["footer_text"]) + '</sub>'

    if "waypoints" in selected:
        fields["waypoints"] = landscape.waypoints(
            result, user, selected, overrides=config["section_motifs"], links=config["waypoint_links"]
        )
    for section in landscape.SECTIONS:
        if section in selected:
            fields[f"{section}_heading"] = landscape.heading(section, config["section_motifs"])

    sources = []
    if "banner" in selected:
        sources.extend(ART.glob("horizon*.svg"))
    if "signature" in selected:
        fields["signature_alt"] = escape(" ".join(config["signature_lines"]))
        result.update(signature(config["signature_lines"]))
    if "footer" in selected:
        sources.append(ART / "ridge.svg")
    if {"projects", "project_cards"}.intersection(selected):
        for key in config["project_icons"]:
            if "projects" in selected or f'src="./assets/icons/{key}.svg"' in fields["project_cards"]:
                result[f"assets/icons/{key}.svg"] = (icon_dir / f"{key}.svg").read_text(encoding="utf-8")
    if {"skills", "stack_wall"}.intersection(selected):
        sources.extend(ART / "skills" / f"{key}.svg" for key in config["skills"])
    for source in sources:
        path = source.relative_to(ART).as_posix().replace("skills/", "icons/")
        markup = source.read_text(encoding="utf-8")
        result[f"assets/{path}"] = banner(markup, user) if "{{user}}" in markup else markup

    if {"skills", "stack_wall"}.intersection(selected):
        cards = {key: skill_card(result, key) for key in config["skills"]}
        if "skills" in selected:
            fields["skills"] = "\n".join(cards.values())
        if "stack_wall" in selected:
            fields["stack_wall"] = "\n".join(
                f'<h3 align="center">{group}</h3>\n<p align="center">\n' +
                "\n".join(cards[key] for key in keys) + "\n</p>"
                for group, keys in skills.grouped(config["skills"])
            )
    template = (ART / "profile.md").read_text(encoding="utf-8")
    blocks = re.split(r"<!-- component:(\w+) -->\n", template)
    sections = dict(zip(blocks[1::2], blocks[2::2]))
    body = "\n\n".join(sections[key].strip() for key in selected) + "\n"
    readme = re.sub(r"\{\{(\w+)\}\}", lambda m: fields[m[1]], body)
    for key in sorted(landscape.MOTIFS):
        path = landscape.mark_path(key)
        if f'src="./{path}"' in readme:
            result[path] = (landscape.ART / f"{key}.svg").read_text(encoding="utf-8")
    result["README.md"] = readme
    result["preview.html"] = preview(user, readme)
    for path, content in result.items():
        if path.endswith(".svg"):
            ElementTree.fromstring(content)
    for ref in re.findall(r'(?:src|srcset)="([^"]+)"', readme):
        if not ref.startswith("./assets/"):
            raise ValueError(f"External image: {ref}")
    for ref in re.findall(r'(?:src|srcset|href)="\./(assets/[^"]+)"', readme):
        if ref not in result:
            raise ValueError(f"Missing asset: {ref}")
    return result


def serialize(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def preview(user, readme):
    # Only the bundled controls may execute. Keep profile data out of the script and its hash.
    page = (ART / "preview.html").read_text(encoding="utf-8")
    script = (ART / "preview.js").read_text(encoding="utf-8")
    digest = b64encode(sha256(script.encode("utf-8")).digest()).decode("ascii")
    return (page.replace("{{digest}}", digest).replace("{{script}}", script)
            .replace("{{user}}", escape(user)).replace("{{readme}}", readme))


def write_profile(target: Path, files: dict[str, str]):
    """Stage all bytes before replacing generated files. Never clear a user's directory."""
    if target.is_symlink() or (target.exists() and any(target.iterdir()) and not (target / "snapshot.json").is_file()):
        raise ValueError(f"Refusing to overwrite unrelated output: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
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
