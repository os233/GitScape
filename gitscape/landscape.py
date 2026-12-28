"""Small, self-contained pixel landscapes shared by README sections, links and project art."""
from html import escape
from pathlib import Path
from unicodedata import east_asian_width
from xml.etree import ElementTree as ET

# Only bundled, hand-drawn artwork is composited into generated SVGs.
ART = Path(__file__).resolve().parents[1] / "art" / "landscape"
MOTIFS = frozenset({"summit", "pine", "ferry", "bridge", "pavilion", "falls", "bamboo", "moon", "lantern"})
SECTIONS = {
    "activity": ("falls", "开发动态", "ACTIVITY"),
    "metrics": ("summit", "开发统计", "METRICS"),
    "projects": ("pavilion", "精选项目", "PROJECTS"),
    "project_cards": ("pavilion", "项目卡片", "PROJECTS"),
    "changelog": ("ferry", "更新日志", "UPDATES"),
    "stack_wall": ("bamboo", "技术图谱", "STACK"),
    "social": ("bridge", "社交链接", "SOCIAL"),
    "status": ("lantern", "当前状态", "STATUS"),
}
PAPER = {
    "light": ("#eef3f1", "#c1d1cd", "#24394a", "#476062"),
    "dark": ("#182730", "#3b515c", "#edf3f1", "#aac0bf"),
}


def mark_path(key):
    if key not in MOTIFS:
        raise ValueError(f"Unknown landscape motif: {key}")
    return f"assets/landscape/{key}.svg"


def heading(section, overrides=None):
    motif, title, _ = SECTIONS[section]
    motif = (overrides or {}).get(section, motif)
    return (f'<h2 align="center"><a name="gitscape-{section}"></a>'
            f'<img src="./{mark_path(motif)}" width="32" height="32" alt=""> {title}</h2>')


def glyph_paths(motif):
    """Only trusted bundled geometry, never references, scripts or caller art."""
    glyph = ET.parse(ART / Path(mark_path(motif)).name).getroot().find("{*}g")
    return "".join(f'<path fill="{p.attrib["fill"]}" d="{p.attrib["d"]}"/>' for p in glyph)


def badge(motif, label, tag, mode, *, custom=False):
    """A small trail sign. Embed the paths, not an external <use> or <image>."""
    paper, edge, ink, muted = PAPER[mode]
    # The four-character Chinese built-ins fit naturally; longer external labels
    # use a slightly smaller size, with a bounded text area for wider fonts.
    label_size = 13 if custom else 14
    width = min(59, sum(13 if east_asian_width(c) in ("W", "F") else 8.5 for c in label))
    fit = f' textLength="{width:g}" lengthAdjust="spacingAndGlyphs"' if custom else ""
    paths = glyph_paths(motif)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="112" height="44" viewBox="0 0 112 44" role="img" aria-labelledby="t">
<title id="t">{escape(label)}</title>
<g shape-rendering="crispEdges">
  <path fill="{edge}" d="M3 2h106v2h3v36h-3v2H3v-2H0V4h3z"/>
  <path fill="{paper}" d="M4 3h104v2h3v34h-3v2H4v-2H1V5h3z"/>
  <path fill="{edge}" d="M38 8h1v28h-1z"/>
  <g transform="translate(3 6) scale(2)">{paths}</g>
</g>
<g font-family="system-ui, sans-serif">
  <text x="45" y="21" fill="{ink}" font-size="{label_size}" font-weight="650"{fit}>{escape(label)}</text>
  <text x="45" y="34" fill="{muted}" font-size="9" letter-spacing=".9">{escape(tag)}</text>
</g>
</svg>
'''


def waypoints(files, user, selected, *, overrides=None, links=()):
    """Link to visible sections and a few explicitly configured external destinations."""
    overrides = overrides or {}
    stops = [(key, overrides.get(key, SECTIONS[key][0]), *SECTIONS[key][1:], f"#gitscape-{key}", False)
             for key in selected if key in SECTIONS]
    if not stops and not links:
        stops = [("repos", "pavilion", "公开仓库", "REPOS", f"https://github.com/{user}?tab=repositories", False),
                 ("calendar", "falls", "贡献日历", "CALENDAR", f"https://github.com/users/{user}/contributions", False)]
    stops.extend((f"link-{i}", link["motif"], link["label"], "LINK ↗", link["url"], True)
                 for i, link in enumerate(links, 1))
    markup = []
    for key, motif, label, tag, href, custom in stops:
        path = f"assets/waypoints/{key}"
        for mode in PAPER:
            files[f"{path}-{mode}.svg"] = badge(motif, label, tag, mode, custom=custom)
        markup.append(f'  <a href="{escape(href)}"><picture>'
                     f'<source media="(prefers-color-scheme: dark)" srcset="./{path}-dark.svg">'
                     f'<img src="./{path}-light.svg" width="112" height="44" alt="{escape(label)}"></picture></a>')
    # Whitespace between links gives browsers a natural wrap point on small screens.
    return '<p align="center">\n' + "\n".join(markup) + "\n</p>"
