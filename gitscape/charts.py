"""Render the 56 most recent finished days of the public GitHub calendar."""
from __future__ import annotations

from collections import Counter
from collections import defaultdict
from datetime import date, timedelta
from html import escape
from html.parser import HTMLParser
import math
import re

# Chart tokens mirror Flow Ledger; surrounding chrome is GitHub’s.
COLORS = {
    "light": ("#f7f8fa", "#dfe3eb", "#171a21", "#485267", "#7297ef", "#2456c6", "#e8eefc"),
    "dark": ("#181c24", "#3b4557", "#f1f3f8", "#c0c8d8", "#92b2ff", "#92b2ff", "#243150"),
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


def metric_cards(repos: list[dict], stats: dict, mode: str, compact: bool = False) -> str:
    _, line, ink, secondary, _, accent, rail = COLORS[mode]
    shares = Counter(r["language"] for r in repos if r["language"])
    top = sorted(shares.items(), key=lambda p: (-p[1], p[0].casefold()))[:3]
    width = 386 if compact else 720
    summary = "   ·   ".join(f"{name[:15]} {n}" for name, n in top) or "暂无主要语言"
    rank = escape(stats["rank"])
    rank_summary = f"GitScape 活跃指数：{stats['rank']}，快照 {stats['date']}。"
    arc = float(stats["ring"]) * 2 * math.pi * 26
    labels = [("获星", "stars"), ("近一年提交", "commits"), ("Pull requests", "prs"),
              ("Issues", "issues"), ("近一年提交仓库", "contribs")]
    if stats.get("metrics_source") == "graphql":
        rank_summary += "GitHub GraphQL 近 365 天贡献。"
        labels[2:4] = [("近一年 PR", "prs"), ("近一年 Issue", "issues")]
    rows = []
    for i, (label, key) in enumerate(labels):
        y = 51 + i*24
        value = "未统计" if stats[key] is None else str(int(stats[key]))
        rows.append(f'<text x="149" y="{y}" font-size="16" fill="{secondary}">{label}</text>'
                    f'<text x="364" y="{y}" font-size="17" font-weight="680" text-anchor="end" fill="{ink}">{value}</text>')
    panel = f"""
<circle cx="62" cy="86" r="26" fill="none" stroke="{rail}" stroke-width="5"/>
<path d="M62 60a26 26 0 1 1 0 52a26 26 0 1 1 0 -52" fill="none" stroke="{accent}" stroke-width="5"
 stroke-linecap="butt" stroke-dasharray="{arc:.2f} 164"/>
<text x="62" y="94" text-anchor="middle" fill="{ink}" font-size="23" font-weight="740">{rank}</text>
<text x="62" y="138" text-anchor="middle" fill="{secondary}" font-size="12">{stats['score']:.2f} / 100</text>
<path d="M117 36v118" stroke="{line}"/>
{''.join(rows)}
"""
    total = sum(shares.values())
    x, y = (22, 198) if compact else (449, 18)
    bar_width = width - x - 22
    colors = ("#638cff", "#a78bfa", "#27b4bf")
    language = f'<path d="{"M22 168h342" if compact else "M416 11v143"}" stroke="{line}"/>'
    language += f'<text x="{x}" y="{y}" fill="{secondary}" font-size="14">主要语言 · {total} 个仓库</text>'
    for i, (name, n) in enumerate(top):
        baseline = y + 38 * (i + 1)
        ratio = n / total
        language += (
            f'<text x="{x}" y="{baseline}" font-size="15" fill="{ink}">{escape(name[:20])}</text>'
            f'<text x="{width-22}" y="{baseline}" text-anchor="end" fill="{secondary}" font-size="14">{ratio:.1%}</text>'
            f'<rect x="{x}" y="{baseline+7}" width="{bar_width}" height="5" rx="2.5" fill="{rail}"/>'
            f'<rect x="{x}" y="{baseline+7}" width="{bar_width*ratio:.2f}" height="5" rx="2.5" fill="{colors[i]}"/>'
        )
    body = f"""
<text x="22" y="18" fill="{secondary}" font-size="12" letter-spacing="1.5">GITSCAPE INDEX</text>
<text x="364" y="18" text-anchor="end" fill="{secondary}" font-size="12">{escape(stats['date'])}</text>
{panel}
{language}
"""
    return svg("GitHub 统计与主要语言", f"{rank_summary}主要语言按公开仓库计数：{summary}。",
               f'<g transform="translate(0 6)">{body}</g>', 230 + 38 * len(top) if compact else 172, width)


def activity_graph(days: dict[date, int], weeks: list[tuple[date, int]], mode: str, compact: bool = False) -> str:
    _, line, ink, secondary, regular, accent, _ = COLORS[mode]
    grid_opacity = ".42" if mode == "dark" else ".58"
    width, height = (386, 264) if compact else (720, 282)
    start, end = weeks[0][0], weeks[-1][0] + timedelta(days=6)
    series = [days[start + timedelta(days=i)] for i in range(56)]
    total, active, peak = sum(series), sum(n > 0 for n in series), max(series)
    cap = max(4, ((peak + 3) // 4) * 4)
    left, right, top, bottom = 46, width - 30, 116, height - 43
    xs = [left + (right-left)*i/55 for i in range(56)]
    y_at = lambda n: bottom - (bottom-top)*n/cap
    defs = f"""<defs><linearGradient id="area" x2="0" y2="1">
<stop stop-color="{regular}" stop-opacity=".30"/><stop offset="1" stop-color="{regular}" stop-opacity=".015"/>
</linearGradient><linearGradient id="trend">
<stop stop-color="#638cff"/><stop offset="1" stop-color="#a78bfa"/>
</linearGradient></defs>"""
    grid = []
    for i in range(5):
        n = cap*i//4
        y = y_at(n)
        grid.append(f'<path d="M{left} {y:g}H{right}" stroke="{line}" stroke-opacity="{grid_opacity}"/>')
        grid.append(f'<text x="{left-9}" y="{y+4:g}" text-anchor="end" fill="{secondary}" font-size="12">{n}</text>')
    labels = []
    for i in ([0, 28, 55] if compact else [0, 14, 28, 42, 55]):
        label = (start + timedelta(days=i)).strftime("%m/%d")
        labels.append(f'<text x="{xs[i]:.2f}" y="{height-18}" text-anchor="middle" fill="{secondary}" font-size="13">{label}</text>')
    path = " ".join(f"{x:.2f},{y_at(n):.2f}" for x, n in zip(xs, series))
    stroke = "url(#trend)" if min(series) != peak else accent
    highlights = []
    if peak:
        for x, n in zip(xs, series):
            if n == peak:
                highlights.append(f'<circle cx="{x:.2f}" cy="{y_at(n):.2f}" r="4" fill="#fdba74" stroke="{ink}"/>')
    summary = []
    for i, (value, label) in enumerate(((total, "可见贡献"), (active, "活跃天数"), (peak, "单日最高"))):
        center = width * (2*i+1) / 6
        summary.append(
            f'<text x="{center}" y="67" font-size="28" font-weight="700" fill="{ink}">{value}</text>'
            f'<text x="{center}" y="89" font-size="14" fill="{secondary}">{label}</text>'
        )
    body = f"""
{defs}
<text x="22" y="29" fill="{secondary}" font-size="12" letter-spacing="1.35">DAILY ACTIVITY</text>
<text x="{width-22}" y="29" text-anchor="end" fill="{secondary}" font-size="12">{start:%m/%d} – {end:%m/%d}</text>
<g text-anchor="middle">{''.join(summary)}</g>
{''.join(grid)}
<polygon points="{left},{bottom} {path} {right},{bottom}" fill="url(#area)"/>
<polyline points="{path}" fill="none" stroke="{stroke}" stroke-width="2.5" stroke-linejoin="round"/>
{''.join(highlights)}
{''.join(labels)}
"""
    return svg("每日贡献走势", f"{start} 至 {end} 的最近 56 天：{total} 次 GitHub 主页可见贡献、{active} 个活跃日、单日最高 {peak} 次。", body, height, width)
