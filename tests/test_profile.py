from datetime import date, timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from gitscape import build, charts as activity, data, projects

ROOT = projects.ROOT
TODAY = date(2026, 12, 16)

class ProfileActivity(unittest.TestCase):
    def setUp(self):
        self.days = {TODAY - timedelta(days=i): 1 for i in range(57)}
        self.days[TODAY] = 991

    def test_rolling_window_ends_yesterday_even_midweek(self):
        weeks, active = activity.summarize(self.days, TODAY)
        self.assertEqual(weeks[0][0], TODAY - timedelta(days=56))
        self.assertEqual(weeks[-1][0] + timedelta(days=6), TODAY - timedelta(days=1))
        self.assertEqual(sum(n for _, n in weeks), 56)
        self.assertEqual(active, 56)
        svg = activity.activity_graph(self.days, weeks, "dark")
        self.assertIn("10/21 – 12/15", svg)
        self.assertNotIn("991", svg)

    def test_missing_calendar_date_cannot_publish_zeroes(self):
        del self.days[TODAY - timedelta(days=4)]
        with self.assertRaisesRegex(ValueError, "incomplete"):
            activity.summarize(self.days, TODAY)

    def test_calendar_parsing(self):
        doc = activity.Calendar()
        doc.feed('<td data-date="2026-01-01" id="c1"></td><tool-tip for="c1">1,234 contributions</tool-tip>')
        self.assertEqual(doc.counts(), {date(2026, 1, 1): 1234})

    def test_score_caps_and_zero(self):
        empty = dict(date=TODAY.isoformat(), user="example", commits=0, prs=0, issues=0, stars=0,
                     languages=[], projects=[], contribs=0)
        self.assertEqual(data.score(empty, 0)["score"], 0)
        full = empty | dict(commits=1500, stars=200, prs=150, languages=list("ABCDEF"),
                            projects=[{"event": {"date": "2026-12-15T00:00:00Z"}}] * 8)
        self.assertEqual(data.score(full, 56)["score"], 100)
        self.assertEqual(data.score(full, 56)["rank"], "S")

    def test_search_rejects_partial_results(self):
        with patch.object(projects, "api", return_value={"incomplete_results": True}):
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                data.search("issues", "author:example")

    def test_commit_pages_distinct_repos(self):
        items = [{"sha": str(i), "repository": {"id": i % 3, "private": False}} for i in range(101)]
        pages = [{"total_count": 101, "items": items[:100]}, {"total_count": 101, "items": items[100:]}]
        with patch.object(data, "search", side_effect=pages):
            self.assertEqual(data.commits("example", TODAY, TODAY), (101, {0, 1, 2}))
        pages[1]["items"] = items[:1]
        with patch.object(data, "search", side_effect=pages):
            with self.assertRaisesRegex(ValueError, "duplicate"):
                data.commits("example", TODAY, TODAY)

    def test_large_commit_total_does_not_report_a_partial_repo_count(self):
        with patch.object(data, "search", return_value={"total_count": 801}) as search:
            self.assertEqual(data.commits("example", TODAY - timedelta(days=1), TODAY), (801, None))
            search.assert_called_once()

    def test_reject_private_commit(self):
        result = dict(total_count=1, items=[{"repository": {"private": True}}])
        with patch.object(data, "search", return_value=result):
            with self.assertRaisesRegex(ValueError, "Non-public"):
                data.commits("example", TODAY, TODAY)


class ProfileBuild(unittest.TestCase):
    def setUp(self):
        self.snapshot = json.loads((ROOT / "profile/snapshot.json").read_text(encoding="utf-8"))

        self.config = {"user": self.snapshot["user"], "components": ["signature", "activity", "metrics", "projects"]}

    def test_skills_fit_two_columns_on_a_320px_phone(self):
        keys = ["python", "javascript", "kotlin", "githubactions"]
        files = build.render(self.config | {"components": ["skills"], "skills": keys}, self.snapshot)
        page = files["README.md"]
        self.assertEqual(page.count("<picture>"), len(keys))
        self.assertNotIn('width="148"', page)
        for key in keys:
            with self.subTest(key=key):
                path = f"assets/skills-compact/{key}.svg"
                self.assertIn(f'<source media="(max-width: 389px)" srcset="./{path}">', page)
                compact = ET.fromstring(files[path])
                wide = ET.fromstring(files[f"assets/icons/{key}.svg"])
                self.assertEqual(wide.get("width"), "148")
                self.assertLessEqual(int(compact.get("width")) * 2 + 4, 238)
                self.assertEqual(compact.get("viewBox"), "0 0 112 80")
                title = wide.findtext("{*}title")
                self.assertIn(f'<img src="./assets/icons/{key}.svg" alt="{title}">', page)
                self.assertEqual([e.text for e in compact.findall("{*}text")],
                                 [e.text for e in wide.findall("{*}text")])
                self.assertEqual([e.get("d") for e in compact.find("{*}g")],
                                 [e.get("d") for e in wide.find("{*}g")])
                self.assertEqual(wide.find("{*}path[@class='plate']").get("d"),
                                 "M6 3H142V5H146V49H142V51H6V49H2V5H6z")
                self.assertEqual(compact.find("{*}path[@class='plate']").get("d"),
                                 "M6 3H106V5H110V75H106V77H6V75H2V5H6z")

    def test_custom_skill_with_other_geometry_keeps_its_original_art(self):
        files = {"assets/icons/other.svg": '<svg><title>A &amp; B</title></svg>'}
        self.assertIn('width="148" alt="A &amp; B"', build.skill_card(files, "other"))
        self.assertEqual(len(files), 1)

    def test_render_offline_with_local_images(self):
        with patch.object(projects.OPENER, "open", side_effect=AssertionError("Network")):
            files = build.render(self.config, self.snapshot)
        self.assertIn("prefers-reduced-motion", files["README.md"])
        self.assertIn("compact-dark.svg", files["README.md"])
        for name, text in files.items():
            if name.endswith(".svg"):
                root = ET.fromstring(text)
                for node in root.iter():
                    self.assertNotIn(node.tag.split("}")[-1], {"script", "image", "foreignObject"})
                    for attr, value in node.attrib.items():
                        if attr.endswith("href"):
                            self.assertTrue(value.startswith("#"))
                self.assertNotRegex(text, r"@import|url\(['\"]?https?://")
            self.assertNotRegex(text.lower(), "devicon|github-readme-stats|vercel.app")

    def test_account_and_input_checks(self):
        with self.assertRaises(ValueError):
            build.render(self.config | {"user": "../bad"}, self.snapshot)
        with self.assertRaises(ValueError):
            build.render(self.config, self.snapshot | {"user": "other"})
        with self.assertRaises(ValueError):
            build.render(self.config, self.snapshot | {"prs": -1})
        with self.assertRaises(ValueError):
            build.read_event("me", "repo", {"repo": "repo", "url": "javascript:alert(1)"})

    def test_rebuild_and_preservation(self):
        with TemporaryDirectory() as directory:
            root = Path(directory) / "profile"
            files = build.render(self.config, self.snapshot)
            build.write_profile(root, files)
            before = {f: (root / f).read_bytes() for f in files}
            build.write_profile(root, build.render(self.config, self.snapshot))
            with self.assertRaisesRegex(ValueError, "incomplete"):
                build.write_profile(root, build.render(self.config, self.snapshot | {"days": {}}))
            self.assertEqual(before, {f: (root / f).read_bytes() for f in files})

    def test_unknown_directory_untouched(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "README.md"
            path.write_text("existing")
            with self.assertRaises(ValueError):
                build.write_profile(path.parent, {"README.md": "unsafe"})
            self.assertEqual(path.read_text(), "existing")
