"""Layout checks on the generated artifacts, without fonts, a browser or live data."""
from datetime import date, timedelta
import json
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

from gitscape import build, charts, data

ROOT = Path(__file__).resolve().parents[1]


class FieldNotes(unittest.TestCase):
    def test_banner_variants_keep_every_character_and_legible_type(self):
        for login in ("x", "octocat", "a"*14, "a"*15, "w"*25, "abcdefghijklmnopqrstuvwxyz-0123456789ab"):
            files = build.render(dict(user=login, components=["banner"]), {"user": login})
            readme = files["README.md"]
            paths = ("horizon-compact-dark.svg", "horizon-compact-light.svg", "horizon.svg", "horizon-light.svg")
            self.assertEqual(sorted(paths, key=readme.index), list(paths))
            for name in paths:
                root = ET.fromstring(files["assets/" + name])
                self.assertEqual(root.findtext("{*}title"), login)
                account = root.find(".//*[@id='account']")
                rows = account.findall("{*}tspan")
                self.assertEqual("".join(t.text for t in rows), login)
                self.assertEqual(len({r.get("y") for r in rows}), len(rows))
                compact = "compact" in name
                self.assertEqual(root.get("width"), "300" if compact else "720")
                self.assertGreaterEqual(int(account.get("font-size")), 18)
                self.assertTrue(all(int(t.get("y")) < int(root.get("height")) - 10 for t in rows))
                self.assertIn("prefers-reduced-motion: no-preference", files["assets/" + name])

    def test_plate_semantics_for_flat_zero_and_tied_peaks(self):
        today = date(2026, 12, 25)
        days = {today-timedelta(days=i): 1 for i in range(1, 57)}
        for values, summary in (([0]*56, "暂无可见贡献"), ([1]*56, "每日均为 1 次"),
                                ([0, 3]*28, "峰值共 28 天")):
            source = dict(zip(sorted(days), values))
            weeks, active = charts.summarize(source, today)
            for mode in ("light", "dark"):
                for phone in (False, True):
                    root = ET.fromstring(charts.activity_graph(source, weeks, mode, phone))
                    self.assertIn(summary, root.findtext("{*}desc"))
                    self.assertIn(f"{active} 个活跃日", root.findtext("{*}desc"))
                    self.assertEqual(len(root.find(".//{*}polyline").get("points").split()), 56)
                    self.assertEqual(sum("l4 4-4 4-4-4z" in p.get("d", "") for p in root.iterfind(".//{*}path")),
                                     int(len(set(values))>1))

    def test_empty_unknown_and_long_language_labels(self):
        snap = json.loads((ROOT / "profile/snapshot.json").read_text(encoding="utf-8"))
        stats = data.score(snap | {"contribs": None}, 0)
        name = "VeryLongLaboratoryLanguage名字" * 3
        for mode in ("light","dark"):
            for compact in (False, True):
                for repos in ([], [{"language": name}]):
                    card = ET.fromstring(charts.metric_cards(repos, stats, mode, compact))
                    texts = [t.text for t in card.iterfind(".//{*}text")]
                    self.assertIn("未统计", texts)
                    if repos:
                        self.assertIn(name, card.findtext("{*}desc"))
                        self.assertTrue(any(t and t.endswith("…") for t in texts))
                        self.assertIn("100.0%", texts)
                    else:
                        self.assertIn("暂无标注主要语言的仓库", texts)

    def test_secondary_ink_on_correct_and_fallback_backgrounds(self):
        def rgb(color):
            return [int(color[i:i+2], 16) / 255 for i in (1, 3, 5)]

        def luminance(color):
            v = [s / 12.92 if s <= .04045 else ((s+.055)/1.055)**2.4 for s in color]
            return sum(a*b for a, b in zip((.2126, .7152, .0722), v))

        for paper, edge, _, muted, *_ in charts.COLORS.values():
            plate = ET.fromstring(charts.plate(320, 254, paper, edge))
            opacity = float(plate.get("fill-opacity"))
            for ground in ("#ffffff", "#0d1117"):
                composite = [p * opacity + g * (1-opacity) for p, g in zip(rgb(paper), rgb(ground))]
                lo, hi = sorted((luminance(rgb(muted)), luminance(composite)))
                self.assertGreaterEqual((hi+.05)/(lo+.05), 4.5)

    def test_readme_image_alternatives_use_the_same_snapshot_as_the_svg(self):
        from html import escape
        snap = json.loads((ROOT / "profile/snapshot.json").read_text(encoding="utf-8"))
        files = build.render(dict(user=snap["user"], components=["activity", "metrics"]), snap)
        for section in ("activity", "metrics"):
            desc = ET.fromstring(files[f"assets/{section}-light.svg"]).findtext("{*}desc")
            self.assertIn(f'alt="{escape(desc)}"', files["README.md"])

    def test_readme_banner_examples_are_real_renderer_output(self):
        files = build.render(dict(user="GitScape", components=["banner"]), {"user": "GitScape"})
        for path, svg in files.items():
            if path.endswith(".svg"):
                self.assertEqual((ROOT / "examples" / Path(path).name).read_text(encoding="utf-8"), svg)
