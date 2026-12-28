"""Build an offline, self-contained gallery of bundled icon and component art."""
from argparse import ArgumentParser
from base64 import b64encode
import json
import tomllib
from html import escape
from xml.etree import ElementTree as ET
from . import build, landscape, settings

from .skills import GROUPS, grouped

MARKS = ("summit", "pine", "ferry", "pavilion", "bridge", "falls", "bamboo", "moon", "lantern")
TITLES = ("层峦", "听松", "江舟", "山亭", "石桥", "流泉", "疏竹", "云月", "引灯")


def image(svg, label, attrs=""):
    uri = "data:image/svg+xml;base64," + b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img src="{uri}" alt="{escape(label)}" {attrs}>'


def glyph_svg(key):
    """Export the same technology glyph as an independent 16px-grid SVG."""
    if key not in {name for group in GROUPS.values() for name in group}:
        raise ValueError("Unknown technology glyph")
    card = ET.parse(settings.ART / "skills" / f"{key}.svg").getroot()
    glyph = card.find("{*}g")
    glyph.attrib.pop("transform")
    title = escape(card.findtext("{*}title"))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" width="32" height="32" role="img">'
            f'<title>{title}</title>{ET.tostring(glyph, encoding="unicode")}</svg>\n')


def render():
    keys = [key for group in GROUPS.values() for key in group]
    cards = build.render({"user": "octocat", "components": ["skills"], "skills": keys}, {"user": "octocat"})
    marks = []
    for key, title in zip(MARKS, TITLES):
        svg = (landscape.ART / f"{key}.svg").read_text(encoding="utf-8")
        marks.append(f'<div class="mark">{image(svg, title, "width=32 height=32")}<b>{title}</b>'
                     f'<code>{key}</code><span>{image(svg, "", "width=16 height=16")}<small>16px</small></span></div>')
    groups = []
    for group, names in GROUPS.items():
        samples = "".join(image(cards[f"assets/icons/{key}.svg"], key, "width=148 height=54") for key in names)
        groups.append(f'<h3>{group}</h3><div class="cards">{samples}</div>')
    signs = []
    nav = {}
    landscape.waypoints(nav, "octocat", ["waypoints", "projects", "activity", "metrics"], links=(
        {"label": "文档", "motif": "bamboo", "url": "https://docs.github.com/"},
        {"label": "示例站", "motif": "moon", "url": "https://example.org/"},
    ))
    for name in ("projects", "activity", "metrics", "link-1", "link-2"):
        label = name
        dark = image(nav[f"assets/waypoints/{name}-dark.svg"], label, 'class="dark" width=112 height=44')
        light = image(nav[f"assets/waypoints/{name}-light.svg"], label, 'class="light" width=112 height=44')
        signs.append(f'<div class="sign">{dark}{light}</div>')
    glyphs = "".join(f'<div class="glyph">{image(glyph_svg(key), key, "width=16 height=16")}<code>{key}</code></div>'
                     for key in keys)
    compact = "".join(image(cards[f"assets/skills-compact/{key}.svg"], key, "width=112 height=80")
                      for key in ("cpp", "react", "githubactions"))
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<title>山行图鉴 · GitScape</title>
<style>
:root{{color-scheme:light;--ground:#f5f2e9;--ink:#263e49;--muted:#536a67;--border:#ccd5ca;--warm:#ac5934}}
@media(prefers-color-scheme:dark){{:root{{color-scheme:dark;--ground:#14222b;--ink:#e7eee8;--muted:#b4c8c0;--border:#42585d;--warm:#dfa576}}.light{{display:none!important}}}}
@media(prefers-color-scheme:light){{.dark{{display:none!important}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--ground);color:var(--ink);font:14px/1.5 system-ui,sans-serif}}
main{{max-width:760px;margin:auto;padding:25px 32px 20px}}
header{{display:flex;align-items:center;gap:15px;border-bottom:2px solid var(--ink);padding-bottom:12px}}
h1{{letter-spacing:.06em;font-size:32px;margin:0;line-height:1.3}}header aside{{margin-left:auto;font:600 11px/1.65 monospace;text-align:right}}
.kicker,.chapter,footer{{font:600 11px/1.6 monospace;letter-spacing:.10em}}
.kicker,footer,code,small{{color:var(--muted)}}header aside strong,.chapter{{color:var(--warm)}}
h2{{font-size:18px;margin:22px 0 9px;display:flex;align-items:center;gap:10px}}h2:after{{content:"";flex:1;border-bottom:1px solid var(--border)}}
h3{{font-size:12px;font-weight:600;margin:9px 2px 4px;color:var(--muted)}}
.marks{{display:grid;grid-template-columns:repeat(9,1fr);border:1px solid var(--border)}}.mark{{padding:8px 0;text-align:center;border-right:1px dashed var(--border)}}
.mark:last-child{{border:0}}.mark>b,.mark>code{{display:block}}.mark b{{font-size:13px}}.mark code{{font-size:11px}}.mark span{{display:flex;justify-content:center;align-items:center;gap:3px;margin-top:5px}}.mark small{{font:9px monospace}}
img{{max-width:100%;object-fit:contain;vertical-align:middle}}.cards{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));justify-items:center;gap:0 5px}}.samples{{display:flex;flex-wrap:wrap;gap:4px}}.glyphs{{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:5px}}.glyph{{display:flex;align-items:center;gap:5px;border-bottom:1px dashed var(--border);padding:4px 0;min-width:0}}.glyph code{{font-size:10px;overflow-wrap:anywhere}}
footer{{margin-top:18px;border-top:1px solid var(--border);padding-top:8px;display:flex;justify-content:space-between}}
@media(max-width:700px){{.marks{{grid-template-columns:repeat(5,1fr)}}}}
@media(max-width:520px){{main{{padding:16px}}.marks{{grid-template-columns:repeat(3,1fr)}}.cards{{grid-template-columns:repeat(2,minmax(0,1fr))}}.glyphs{{grid-template-columns:repeat(3,minmax(0,1fr))}}header aside{{display:none}}h1{{font-size:26px}}}}
</style></head><body><main>
<header>{image((landscape.ART/"summit.svg").read_text(encoding="utf-8"), "", "width=64 height=64")}<div><div class="kicker">GITSCAPE / FIELD NOTES</div><h1>山行图鉴</h1></div><aside><strong>FIELD KIT 02</strong><br>9 MOTIFS · 18 CARDS</aside></header>
<h2><span class="chapter">01</span> 山水纹样</h2><div class="marks">{"".join(marks)}</div>
<h2><span class="chapter">02</span> 技术卡</h2>{"".join(groups)}
<h2><span class="chapter">03</span> 独立技术图标 · 16px</h2><div class="glyphs">{glyphs}</div>
<h2><span class="chapter">04</span> 山行路标</h2><div class="samples">{"".join(signs)}</div>
<h2><span class="chapter">05</span> 窄屏卡片</h2><div class="samples">{compact}</div>
<footer><span>SVG · 16 × 16 GRID</span><span>GITSCAPE / ART / COMPONENTS</span></footer></main></body></html>\n'''


def component_gallery():
    """Display actual generated cards from the checked-in public demonstration snapshot."""
    root = settings.ART.parent
    config = tomllib.loads((root / "examples/components/profile.toml").read_text(encoding="utf-8"))
    snapshot = json.loads((root / "profile/snapshot.json").read_text(encoding="utf-8"))
    files = build.render(config, snapshot, icon_dir=root / "examples/components/icons")

    def panel(path, label):
        dark = image(files[f"{path}-dark.svg"], label, 'class="dark"')
        light = image(files[f"{path}-light.svg"], label, 'class="light"')
        return f'<div class="panel">{dark}{light}</div>'

    prefix = "assets/components/"

    def samples(kind, label, count, empty=""):
        paths = [prefix + f"{kind}/{i:02d}" for i in range(1, count + 1)]
        return "".join(panel(path, label) for path in paths if f"{path}-light.svg" in files) or empty

    status = panel(prefix + "status/note", "手动状态")
    projects = samples("project_cards", "项目卡片", 2, "<p>暂无公开自有项目。</p>")
    updates = samples("changelog", "更新日志", 2, "<p>暂无公开项目动态。</p>")
    social = samples("social", "社交链接", 3)
    narrow = "".join(panel(prefix + path, label) for path, label in (
        ("status/note-compact", "窄屏状态"), ("project_cards/01-compact", "窄屏项目卡"),
        ("changelog/01-compact", "窄屏日志")) if f"{prefix}{path}-light.svg" in files)
    tech = []
    for group, names in grouped(config["skills"]):
        tech.append(f'<div><small>{group}</small><div class="chips">' +
                    "".join(image(files[f"assets/icons/{key}.svg"], key) for key in names) + "</div></div>")
    logo = image((landscape.ART / "summit.svg").read_text(encoding="utf-8"), "", "width=64 height=64")
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>山行组件库 · GitScape</title><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<style>
:root{{color-scheme:light;--ground:#f5f2e9;--ink:#263e49;--muted:#536a67;--border:#ccd5ca;--warm:#ac5934}}
@media(prefers-color-scheme:dark){{:root{{color-scheme:dark;--ground:#14222b;--ink:#e7eee8;--muted:#b4c8c0;--border:#42585d;--warm:#dfa576}}.light{{display:none!important}}}}
@media(prefers-color-scheme:light){{.dark{{display:none!important}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--ground);color:var(--ink);font:14px/1.5 system-ui,sans-serif}}
main{{max-width:760px;margin:auto;padding:25px 32px 20px}}header{{display:flex;align-items:center;gap:15px;border-bottom:2px solid var(--ink);padding-bottom:12px}}
h1{{letter-spacing:.06em;font-size:30px;margin:0;line-height:1.3}}header aside{{margin-left:auto;font:600 11px/1.65 monospace;text-align:right}}
.kicker,.chapter,footer{{font:600 11px/1.6 monospace;letter-spacing:.10em}}.kicker,footer,small{{color:var(--muted)}}header aside strong,.chapter{{color:var(--warm)}}
h2{{font-size:18px;margin:18px 0 8px;display:flex;align-items:center;gap:10px}}h2:after{{content:"";flex:1;border-bottom:1px solid var(--border)}}small{{font-size:11px}}
img{{max-width:100%;height:auto;vertical-align:middle}}.panel{{max-width:100%;text-align:center;margin:3px 0}}.row{{display:flex;flex-wrap:wrap;gap:7px;align-items:flex-start;justify-content:center}}
.stack{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}}.chips img{{width:100%;max-width:148px}}.chips{{display:flex;flex-wrap:wrap;gap:2px;justify-content:center}}
footer{{margin-top:18px;border-top:1px solid var(--border);padding-top:8px;display:flex;justify-content:space-between;gap:8px}}
@media(max-width:520px){{main{{padding:16px}}.stack{{grid-template-columns:1fr}}header aside{{display:none}}h1{{font-size:25px}}}}
</style><main><header>{logo}<div><div class="kicker">GITSCAPE / COMPONENTS</div><h1>山行组件库</h1></div><aside><strong>FIELD KIT 03</strong><br>5 MODULAR VIEWS</aside></header>
<h2><span class="chapter">01</span> 状态牌 · status</h2>{status}
<h2><span class="chapter">02</span> 技术栈墙 · stack_wall</h2><div class="stack">{''.join(tech)}</div>
<h2><span class="chapter">03</span> 项目卡 · project_cards</h2>{projects}
<h2><span class="chapter">04</span> 更新日志 · changelog</h2>{updates}
<h2><span class="chapter">05</span> 社交链接卡 · social</h2><div class="row">{social}</div>
<h2><span class="chapter">06</span> 窄屏样式 · 224px</h2><div class="row">{narrow}</div>
<footer><span>PUBLIC OCTOCAT SNAPSHOT · {snapshot['date']}</span><span>LOCAL SVG / GITSCAPE</span></footer></main></html>\n"""


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--components", action="store_true", help="Build the optional component gallery from the bundled public snapshot")
    args = parser.parse_args()
    if args.components:
        target = settings.ART.parent / "output" / "catalog" / "components.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(component_gallery(), encoding="utf-8", newline="\n")
        print(target)
        return
    target = settings.ART.parent / "output" / "catalog" / "preview.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render(), encoding="utf-8", newline="\n")
    glyphs = target.parent / "glyphs"
    glyphs.mkdir(exist_ok=True)
    for group in GROUPS.values():
        for key in group:
            (glyphs / f"{key}.svg").write_text(glyph_svg(key), encoding="utf-8", newline="\n")
    print(target)


if __name__ == "__main__":
    main()
