"""Small, self-contained pixel landscapes shared by README sections, links and project art."""
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET

# Only bundled, hand-drawn artwork is composited into generated SVGs.
ART = Path(__file__).resolve().parents[1] / "art" / "landscape"
MOTIFS = frozenset({"summit", "pine", "ferry", "bridge", "pavilion", "falls"})
SECTIONS = {
    "activity": ("falls", "开发动态", "ACTIVITY"),
    "metrics": ("summit", "开发统计", "METRICS"),
    "projects": ("pavilion", "精选项目", "PROJECTS"),
}
PAPER = {
    "light": ("#eef3f1", "#c1d1cd", "#24394a", "#476062"),
    "dark": ("#182730", "#3b515c", "#edf3f1", "#aac0bf"),
}


def mark_path(key):
    if key not in MOTIFS:
        raise ValueError(f"Unknown landscape motif: {key}")
    return f"assets/landscape/{key}.svg"


def heading(section):
    motif, title, _ = SECTIONS[section]
    return (f'<h2 align="center"><a name="gitscape-{section}"></a>'
            f'<img src="./{mark_path(motif)}" width="24" height="24" alt=""> {title}</h2>')


def badge(motif, label, tag, mode):
    """A small trail sign. Embed the paths, not an external <use> or <image>."""
    paper, edge, ink, muted = PAPER[mode]
    glyph = ET.parse(ART / Path(mark_path(motif)).name).getroot().find("{*}g")
    # Geometry is build-time, trusted art; serialize only the original pigment paths.
    paths = "".join(f'<path fill="{p.attrib["fill"]}" d="{p.attrib["d"]}"/>' for p in glyph)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="112" height="44" viewBox="0 0 112 44" role="img" aria-labelledby="t">
<title id="t">{escape(label)}</title>
<g shape-rendering="crispEdges">
  <path fill="{edge}" d="M3 2h106v2h3v36h-3v2H3v-2H0V4h3z"/>
  <path fill="{paper}" d="M4 3h104v2h3v34h-3v2H4v-2H1V5h3z"/>
  <path fill="{edge}" d="M38 8h1v28h-1z"/>
  <g transform="translate(3 6) scale(2)">{paths}</g>
</g>
<g font-family="system-ui, sans-serif">
  <text x="45" y="21" fill="{ink}" font-size="14" font-weight="650">{escape(label)}</text>
  <text x="45" y="34" fill="{muted}" font-size="9" letter-spacing=".9">{escape(tag)}</text>
</g>
</svg>
'''


def waypoints(files, user, selected):
    """Link to visible sections in display order; also useful as a standalone component."""
    stops = [(key, *SECTIONS[key], f"#gitscape-{key}") for key in selected if key in SECTIONS]
    if not stops:
        stops = [("repos", "pavilion", "公开仓库", "REPOS", f"https://github.com/{user}?tab=repositories"),
                 ("calendar", "falls", "贡献日历", "CALENDAR", f"https://github.com/users/{user}/contributions")]
    links = []
    for key, motif, label, tag, href in stops:
        path = f"assets/waypoints/{key}"
        for mode in PAPER:
            files[f"{path}-{mode}.svg"] = badge(motif, label, tag, mode)
        links.append(f'  <a href="{href}"><picture>'
                     f'<source media="(prefers-color-scheme: dark)" srcset="./{path}-dark.svg">'
                     f'<img src="./{path}-light.svg" width="112" height="44" alt="{label}"></picture></a>')
    # Whitespace between links gives browsers a natural wrap point on small screens.
    return '<p align="center">\n' + "\n".join(links) + "\n</p>"
