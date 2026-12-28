"""Reusable local SVG panels for opt-in profile views; no network or raw HTML input."""
from html import escape
from unicodedata import combining, east_asian_width
from urllib.parse import urlsplit

from . import landscape, projects


def clean(value):
    # Keep joiners in public emoji text, but remove control characters that
    # cannot be rendered safely in XML or appear as multiline labels.
    return " ".join("".join(c if c.isprintable() or c == "\u200d" else " "
                            for c in str(value or "")).split())


def clusters(value):
    """Keep common combining sequences, skin tones and joined emoji together."""
    result = []
    for char in value:
        continuation = combining(char) or char == "\u200d" or (
            "\ufe00" <= char <= "\ufe0f" or "\U0001f3fb" <= char <= "\U0001f3ff"
        )
        if result and (continuation or result[-1].endswith("\u200d")):
            result[-1] += char
        else:
            result.append(char)
    return result


def advance(cluster, size):
    char = cluster[0]
    if east_asian_width(char) in ("W", "F"):
        return size
    if char in "MW@%&":
        return size * .9
    if char in "ilI!.,:' ":
        return size * .35
    return size * .62


def lines(value, width, size, count=1):
    """Wrap bounded display text, preserving the full source in title/alt."""
    value = clusters(clean(value))
    output = []
    for row in range(count):
        if not value:
            break
        length, end = 0, 0
        for cluster in value:
            step = advance(cluster, size)
            if length + step > width:
                break
            length += step
            end += 1
        if end == len(value):
            output.append("".join(value))
            break
        if row == count - 1:
            while end and length + advance("…", size) > width:
                end -= 1
                length -= advance(value[end], size)
            output.append("".join(value[:end]).rstrip() + "…")
            break
        # Prefer a space boundary for Latin text; allow CJK to wrap naturally.
        split = max((i for i, cluster in enumerate(value[:end + 1]) if cluster == " "), default=-1)
        if split > end // 2:
            end = split
        output.append("".join(value[:end]).rstrip())
        value = value[max(end, 1):]
        while value and value[0] == " ":
            value.pop(0)
    return output

def text(value, x, y, size, color, width, *, bold=False, count=1, gap=None):
    result = []
    for i, row in enumerate(lines(value, width, size, count)):
        measured = min(width, sum(advance(c, size) for c in clusters(row)))
        # Bound the actual glyph width even under different installed fonts.
        result.append(f'<text x="{x}" y="{y + i * (gap or size + 4)}" fill="{color}" '
                      f'font-size="{size}" font-weight="{650 if bold else 400}" '
                      f'textLength="{measured:.2f}" lengthAdjust="spacingAndGlyphs">{escape(row)}</text>')
    return "".join(result)


def pixels(motif, x, y, scale=2):
    if motif is None:
        return ""
    return f'<g transform="translate({x} {y}) scale({scale})">{landscape.glyph_paths(motif)}</g>'


def frame(width, height, label, mode, shapes, lettering):
    paper, edge, _, _ = landscape.PAPER[mode]
    border = f"M5 2H{width-5}V4H{width-2}V{height-4}H{width-5}V{height-2}H5V{height-4}H2V4H5z"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-labelledby="title">
<title id="title">{escape(clean(label))}</title>
<g shape-rendering="crispEdges"><path fill="{paper}" stroke="{edge}" d="{border}"/>{shapes}</g>
<g font-family="system-ui,sans-serif">{lettering}</g>
</svg>
'''


def card(files, path, label, renderer, *, compact=True, href=None):
    """Use generated source variants just like charts; keep links in HTML, not SVG."""
    for mode in landscape.PAPER:
        files[f"{path}-{mode}.svg"] = renderer(mode, False)
        if compact:
            files[f"{path}-compact-{mode}.svg"] = renderer(mode, True)
    picture = "<picture>"
    if compact:
        picture += (f'<source media="(max-width: 560px) and (prefers-color-scheme: dark)" srcset="./{path}-compact-dark.svg">'
                    f'<source media="(max-width: 560px)" srcset="./{path}-compact-light.svg">')
    picture += (f'<source media="(prefers-color-scheme: dark)" srcset="./{path}-dark.svg">'
                f'<img src="./{path}-light.svg" alt="{escape(clean(label))}"></picture>')
    return f'<a href="{escape(href)}">{picture}</a>' if href else picture


def project_panel(name, description, language, stamp, motif, number, pinned, mode, compact):
    _, edge, ink, muted = landscape.PAPER[mode]
    tag = ("PINNED" if pinned else "PROJECT") + f" / {number:02d}"
    title = f"{name} · {description} · {language} · {stamp}"
    if compact:
        shapes = pixels(motif, 10, 12) + f'<path fill="{edge}" d="M12 86H212V87H12z"/>'
        if not motif:
            shapes += '<path fill="#536d8e" d="M12 12h27v32H12z"/>'
        lettering = (text(tag, 52, 17, 9, muted, 158, bold=True)
                     + text(name, 52, 34, 15, ink, 158, bold=True)
                     + text(description, 12, 60, 13, ink, 200, count=2, gap=16)
                     + text(language, 12, 104, 11, muted, 200)
                     + text(stamp, 12, 119, 11, muted, 200))
        if not motif:
            lettering += text(f"{number:02d}", 15, 33, 13, "#f1f5f7", 23, bold=True)
        return frame(224, 128, title, mode, shapes, lettering)
    shapes = pixels(motif, 16, 29) + f'<path fill="{edge}" d="M485 15H486V77H485z"/>'
    if not motif:
        shapes += '<path fill="#536d8e" d="M17 29h30v32H17z"/>'
    lettering = (text(tag, 65, 21, 10, muted, 400, bold=True)
                 + text(name, 65, 44, 19, ink, 400, bold=True)
                 + text(description, 65, 68, 13, muted, 400)
                 + text(language, 501, 37, 12, ink, 124, bold=True)
                 + text(stamp, 501, 60, 11, muted, 124))
    if not motif:
        lettering += text(f"{number:02d}", 20, 50, 14, "#f1f5f7", 25, bold=True)
    return frame(640, 92, title, mode, shapes, lettering)


def project_cards(files, config, records):
    featured, pinned, _ = projects.selection(records, config["pinned_projects"])
    destinations = projects.project_links(config.get("project_links", {}))
    markup = []
    for i, row in enumerate(featured, 1):
        repo = row["name"]
        home = f'https://github.com/{config["user"]}/{repo}'
        name = config["names"].get(repo, repo)
        description = projects.short_text(config["captions"].get(repo) or row.get("description") or "公开项目")
        language = row.get("language") or "未标注语言"
        stamp = f'{row["event"].date:%Y-%m-%d}' if row["event"] else "暂无公开动态"
        custom = repo in config["project_icons"]
        motif = None if custom else config["project_motifs"].get(repo.casefold(),
                config["section_motifs"].get("project_cards", "pavilion"))
        path = f"assets/components/project_cards/{i:02d}"
        picture = card(files, path, f"{name} · {description} · {language} · {stamp}",
                       lambda mode, compact: project_panel(name, description, language, stamp,
                              motif, i, repo in pinned, mode, compact), href=home)
        icon = f'<img src="./assets/icons/{escape(repo)}.svg" width="22" alt="">&nbsp;' if custom else ""
        links = [f'{icon}<a href="{escape(home)}">{escape(clean(name))} · 仓库 ↗</a>']
        destination = destinations.get(repo.casefold())
        if destination:
            links.append(f'<a href="{escape(destination["url"])}">{escape(destination["label"])} ↗</a>')
        if row["release"] and not (destination and config.get("project_layout") == "showcase"):
            links.append(f'<a href="{escape(row["release"].url)}">{escape(row["release"].title)}</a>')
        markup.append(f'<p align="center">{picture}<br><sub>{" · ".join(links)}</sub></p>')
    if not markup:
        markup.append('<p align="center">暂无公开自有项目。</p>')
    markup.append(f'<p align="center"><sub><a href="https://github.com/{config["user"]}?tab=repositories">全部公开仓库 ↗</a></sub></p>')
    return "\n".join(markup)


def event_kind(event):
    for token, caption, motif in (("/releases/tag/", "RELEASE", "ferry"), ("/pull/", "MERGED PR", "bridge"),
                                  ("/commit/", "COMMIT", "falls")):
        if token in event.url:
            return caption, motif
    return "REPOSITORY", "pavilion"


def event_panel(repo, title, stamp, kind, motif, mode, compact):
    _, edge, ink, muted = landscape.PAPER[mode]
    label = f"{repo} · {title} · {stamp}"
    if compact:
        shapes = pixels(motif, 10, 9, 1) + f'<path fill="{edge}" d="M12 43h200v1H12z"/>'
        lettering = (text(repo, 31, 21, 13, ink, 180, bold=True)
                     + text(f"{stamp} · {kind}", 12, 36, 10, muted, 200)
                     + text(title, 12, 62, 13, ink, 200, count=2, gap=17))
        return frame(224, 92, label, mode, shapes, lettering)
    shapes = pixels(motif, 14, 18) + f'<path fill="{edge}" d="M484 12h1v46h-1z"/>'
    lettering = (text(repo, 60, 23, 12, muted, 408)
                 + text(title, 60, 48, 17, ink, 408, bold=True)
                 + text(kind, 500, 26, 10, muted, 125, bold=True)
                 + text(stamp, 500, 46, 12, ink, 125))
    return frame(640, 72, label, mode, shapes, lettering)


def changelog(files, config, records, snapshot_date):
    _, _, events = projects.selection(records, config["pinned_projects"])
    markup = []
    for i, event in enumerate(events, 1):
        repo = config["names"].get(event.repo, event.repo)
        title = projects.short_text(event.title)
        stamp = f"{event.date:%Y-%m-%d}"
        kind, motif = event_kind(event)
        picture = card(files, f"assets/components/changelog/{i:02d}", f"{repo} · {title} · {stamp}",
                       lambda mode, compact: event_panel(repo, title, stamp, kind, motif, mode, compact), href=event.url)
        markup.append(f'<p align="center">{picture}</p>')
    if not markup:
        markup.append('<p align="center">暂无公开项目动态。</p>')
    if snapshot_date:
        markup.append(f'<p align="center"><sub>公开快照 · {escape(snapshot_date)} · 每仓库最新有效动态，非完整提交历史</sub></p>')
    return "\n".join(markup)


def social_panel(label, host, motif, mode):
    _, _, ink, muted = landscape.PAPER[mode]
    lettering = (text(label, 54, 29, 15, ink, 156, bold=True)
                 + text(host, 54, 47, 11, muted, 156)
                 + text("VISIT ↗", 54, 65, 10, muted, 156, bold=True))
    return frame(224, 80, f"{label} · {host}", mode, pixels(motif, 12, 21), lettering)


def social(files, config):
    links = config["social_links"] or [{"label": "GitHub", "url": f'https://github.com/{config["user"]}',
                                        "motif": "pavilion"}]
    markup = []
    for i, entry in enumerate(links, 1):
        host = urlsplit(entry["url"]).hostname
        markup.append(card(files, f"assets/components/social/{i:02d}", f'{entry["label"]} · {host}',
                           lambda mode, _: social_panel(entry["label"], host, entry["motif"], mode),
                           compact=False, href=entry["url"]))
    return '<p align="center">\n' + "\n".join(markup) + "\n</p>"


def status_panel(title, note, motif, mode, compact):
    _, _, ink, muted = landscape.PAPER[mode]
    if compact:
        lettering = (text("手动近况 · MANUAL", 52, 17, 10, muted, 158, bold=True)
                     + text(title, 52, 35, 14, ink, 158, bold=True)
                     + text(note, 12, 61, 13, muted, 200, count=3, gap=17))
        return frame(224, 110, f"{title} · {note}", mode, pixels(motif, 10, 12), lettering)
    lettering = (text("手动近况 / MANUAL", 64, 21, 10, muted, 559, bold=True)
                 + text(title, 64, 43, 20, ink, 559, bold=True)
                 + text(note, 64, 67, 13, muted, 559))
    return frame(640, 88, f"{title} · {note}", mode, pixels(motif, 16, 28), lettering)


def status(files, config):
    value = config["status"] or {"title": "未设置状态", "note": "可在主页配置中填写自己的近况。", "motif": "lantern"}
    picture = card(files, "assets/components/status/note", f'{value["title"]} · {value["note"]} · 手动近况',
                   lambda mode, compact: status_panel(value["title"], value["note"], value["motif"], mode, compact))
    return f'<p align="center">{picture}<br><sub>手动配置 · 不是实时在线状态</sub></p>'
