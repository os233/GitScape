"""Render the 56 most recent finished days of the public GitHub calendar."""
from __future__ import annotations

from collections import Counter
from collections import defaultdict
from datetime import date, timedelta
from html import escape
from html.parser import HTMLParser
import math
import re

from . import components

# Tinted ink and a restrained blue-green accent; host GitHub chrome stays visible.
COLORS = {
    "light": ("#f4f7f4", "#c5d4d2", "#213c47", "#49616a", "#79a9a5", "#306f78", "#dae5e2"),
    "dark": ("#192a33", "#364f5b", "#e4f1ed", "#adc5c8", "#629b9e", "#87c6c5", "#2c454e"),
}


class Calendar(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.keys: dict[str, date] = {}
        self.labels: dict[str, list[str]] = defaultdict(list)
        self.target: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        key, day = a.get("id"), a.get("data-date")
        if tag == "td" and key and day:
            self.keys[key] = date.fromisoformat(day)
        if tag == "tool-tip":
            self.target = a.get("for")

    def handle_endtag(self, tag: str) -> None:
        if tag == "tool-tip":
            self.target = None

    def handle_data(self, data: str) -> None:
        if self.target:
            self.labels[self.target].append(data)

    def counts(self) -> dict[date, int]:
        days = {}
        for key, day in self.keys.items():
            label = " ".join(self.labels.get(key, []))
            match = re.search(r"\b(No|[\d,]+)\s+contributions?\b", label, re.IGNORECASE)
            if match:
                n = match.group(1)
                days[day] = 0 if n.lower() == "no" else int(n.replace(",", ""))
        return days


def summarize(days: dict[date, int], today: date) -> tuple[list[tuple[date, int]], int]:
    # Leave today out while its contribution count may still be changing.
    end = today - timedelta(days=1)
    start = end - timedelta(days=55)
    included = [start + timedelta(days=i) for i in range(56)]
    missing = [d for d in included if d not in days]
    if missing:
        raise ValueError(f"Calendar is incomplete: {len(missing)} dates missing; refusing to write zeros.")
    weeks = [(included[i], sum(days[d] for d in included[i:i+7])) for i in range(0, 56, 7)]
    return weeks, sum(days[d] > 0 for d in included)


def svg(title: str, desc: str, body: str, height: int, width: int = 720) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="t d">
<title id="t">{escape(title)}</title><desc id="d">{escape(desc)}</desc>
<g style="font-variant-numeric:tabular-nums" font-family="system-ui, -apple-system, Segoe UI, Noto Sans CJK SC, sans-serif">{body}</g>
</svg>
'''


def plate(width, height, paper, line):
    """A quiet, transparent field-note edge (not an outer web-page background)."""
    return (f'<path d="M8 1H{width-8}l7 7v{height-16}l-7 7H8l-7-7V8z" '
            f'fill="{paper}" fill-opacity=".90" stroke="{line}" stroke-width="1"/>')


def heading(label, stamp, width, muted, accent):
    return (f'<path fill="{accent}" d="M18 18h5v5h-5z"/>'
            f'<text x="29" y="25" fill="{muted}" font-size="12" letter-spacing="1.1">{label}</text>'
            f'<text x="{width-18}" y="25" text-anchor="end" fill="{muted}" font-size="12">{escape(stamp)}</text>')


def metric_cards(repos: list[dict], stats: dict, mode: str, compact: bool = False) -> str:
    paper, line, ink, muted, _, accent, rail = COLORS[mode]
    shares = Counter(r["language"] for r in repos if r["language"])
    top = sorted(shares.items(), key=lambda p: (-p[1], p[0].casefold()))[:3]
    total = sum(shares.values())
    width = 320 if compact else 720
    height = 232 + 36 * max(1, len(top)) if compact else 200

    labels = [("获星", "stars"), ("近一年提交", "commits"), ("Pull requests", "prs"),
              ("Issues", "issues"), ("近一年提交仓库", "contribs")]
    source = ""
    if stats.get("metrics_source") == "graphql":
        labels[2:4] = [("近一年 PR", "prs"), ("近一年 Issue", "issues")]
        source = "GitHub GraphQL 近 365 天贡献。"

    body = [plate(width, height, paper, line), heading("GITSCAPE INDEX", stats["date"], width, muted, accent)]
    cx, cy, radius = (55, 93, 30) if compact else (68, 98, 34)
    score = f"{stats['score']:.2f}".rstrip("0").rstrip(".")
    circumference = 2 * math.pi * radius
    ring = stats["ring"] * circumference
    body.append(f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{rail}" stroke-width="5"/>')
    if ring:
        body.append(f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{accent}" stroke-width="5" '
                    f'stroke-dasharray="{ring:.3f} {circumference:.3f}" transform="rotate(-90 {cx} {cy})"/>')
    body.append(f'<g text-anchor="middle"><text x="{cx}" y="{cy+7}" fill="{ink}" font-size="{19 if len(score)>4 else 23}" '
                f'font-weight="700">{score}</text><text x="{cx}" y="{cy+radius+22}" fill="{ink}" font-size="14">活跃指数</text>'
                f'<text x="{cx}" y="{cy+radius+41}" fill="{muted}" font-size="12">{escape(stats["rank"])} 档 · 满分 100</text></g>')
    x, right, start = (108, 302, 57) if compact else (150, 360, 60)
    values = []
    for i, (label, key) in enumerate(labels):
        y = start + 27 * i
        value = "未统计" if stats[key] is None else str(int(stats[key]))
        values.append(f"{label}：{value}")
        body.append(f'<text x="{x}" y="{y}" fill="{muted}" font-size="15">{label}</text>'
                    f'<text x="{right}" y="{y}" fill="{ink}" text-anchor="end" font-size="16" font-weight="650">{value}</text>')

    x, y = (18, 210) if compact else (408, 57)
    rule = "M18 183h284" if compact else "M386 44v126"
    count_note = f"{total} 个有主语言的仓库" if total else "仅计已标注主语言"
    body.append(f'<path d="{rule}" stroke="{line}"/><text x="{x}" y="{y}" fill="{ink}" font-size="15" '
                f'font-weight="650">主要语言</text><text x="{width-18}" y="{y}" text-anchor="end" '
                f'fill="{muted}" font-size="13">{count_note}</text>')
    bar = width - x - 18
    for i, (name, count) in enumerate(top):
        baseline = y + 30 + 36 * i
        ratio = count / total
        # Reserve a separate right column for the percentage; keep the full
        # source label in the accessible description under every font/locale.
        body.append(components.text(name, x, baseline, 15, ink, bar - 65)
                    + f'<text x="{width-18}" y="{baseline}" text-anchor="end" fill="{muted}" font-size="14">{ratio:.1%}</text>'
                    + f'<rect x="{x}" y="{baseline+6}" width="{bar}" height="4" fill="{rail}"/>'
                    + f'<rect x="{x}" y="{baseline+6}" width="{bar*ratio:.2f}" height="4" fill="{accent}"/>')
    if not top:
        body.append(f'<text x="{x}" y="{y+32}" fill="{muted}" font-size="14">暂无标注主要语言的仓库</text>')
    summary = "，".join(f"{name} {n}" for name, n in top) or "暂无主要语言"
    desc = (f"GitScape 自定义活跃指数：{stats['score']:.2f}/100，{stats['rank']} 档，快照 {stats['date']}。"
            f"{source}{'；'.join(values)}。主要语言按公开仓库计数：{summary}。")
    return svg("GitHub 统计与主要语言", desc, "".join(body), height, width)


def activity_graph(days: dict[date, int], weeks: list[tuple[date, int]], mode: str, compact: bool = False) -> str:
    paper, line, ink, muted, fill, accent, rail = COLORS[mode]
    width, height = (320, 254) if compact else (720, 252)
    start, end = weeks[0][0], weeks[-1][0] + timedelta(days=6)
    series = [days[start + timedelta(days=i)] for i in range(56)]
    total, active, peak = sum(series), sum(n > 0 for n in series), max(series)
    cap = max(4, ((peak + 3) // 4) * 4)
    left, right, top, bottom = max(32, len(str(cap))*8+12), width-22, 109, height-39
    xs = [left + (right-left)*i/55 for i in range(56)]

    def y_at(n):
        return bottom - (bottom-top)*n/cap

    body = [plate(width, height, paper, line), heading("DAILY ACTIVITY", f"{start:%m/%d} – {end:%m/%d}", width, muted, accent)]
    body.append(f'<defs><linearGradient id="area" x2="0" y2="1"><stop stop-color="{fill}" stop-opacity=".34"/>'
                f'<stop offset="1" stop-color="{fill}" stop-opacity=".035"/></linearGradient></defs>')
    for i, (value, label) in enumerate(((total, "可见贡献"), (active, "活跃天数"), (peak, "单日最高"))):
        center = width * (2*i+1) / 6
        if i:
            body.append(f'<path d="M{width*i/3:.2f} 43v35" stroke="{line}"/>')
        body.append(f'<g text-anchor="middle"><text x="{center:.2f}" y="62" font-size="{24 if compact else 27}" '
                    f'font-weight="700" fill="{ink}">{value}</text>'
                    f'<text x="{center:.2f}" y="84" font-size="14" fill="{muted}">{label}</text></g>')
    for i in range(5):
        n = cap*i//4
        y = y_at(n)
        body.append(f'<path d="M{left} {y:g}H{right}" stroke="{rail if i else line}" stroke-dasharray="{("3 4" if i else "none")}"/>'
                    f'<text x="{left-7}" y="{y+4:g}" text-anchor="end" fill="{muted}" font-size="12">{n}</text>')
    points = " ".join(f"{x:.2f},{y_at(n):.2f}" for x, n in zip(xs, series))
    body.append(f'<polygon points="{left},{bottom} {points} {right},{bottom}" fill="url(#area)"/>'
                f'<polyline points="{points}" fill="none" stroke="{accent}" stroke-width="2.5" stroke-linejoin="round"/>')
    detail = ""
    if not peak:
        detail = "这 56 天暂无可见贡献"
    elif min(series) == peak:
        detail = f"每日均为 {peak} 次"
    if detail:
        # A faithful zero or flat line with an explicit explanation, never fabricated variation.
        body.append(f'<text x="{(left+right)/2:g}" y="{(top+bottom)/2+5:g}" text-anchor="middle" fill="{muted}" '
                    f'font-size="14" stroke="{paper}" stroke-width="5" paint-order="stroke">{detail}</text>')
    else:
        first = series.index(peak)
        px, py = xs[first], y_at(peak)
        body.append(f'<path d="M{px:.2f} {py-4:.2f}l4 4-4 4-4-4z" fill="{ink}" stroke="{paper}" stroke-width="1.5"/>')
        detail = f"峰值共 {series.count(peak)} 天，菱形标首日。"
    for i in ([0, 28, 55] if compact else [0, 14, 28, 42, 55]):
        label = (start + timedelta(days=i)).strftime("%m/%d")
        body.append(f'<text x="{xs[i]:.2f}" y="{height-15}" text-anchor="middle" fill="{muted}" font-size="13">{label}</text>')
    desc = f"{start} 至 {end} 的最近 56 天：{total} 次 GitHub 主页可见贡献、{active} 个活跃日、单日最高 {peak} 次。{detail}"
    return svg("每日贡献走势", desc, "".join(body), height, width)
