"""Composition, shared public data and safe local panel contracts."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from gitscape import build, catalog, components, data, projects, settings
from gitscape.__main__ import main


class ComponentLibrary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = json.loads((projects.ROOT / "profile/snapshot.json").read_text(encoding="utf-8"))
        cls.user = cls.snapshot["user"]

    def test_legacy_default_does_not_pick_new_optional_components(self):
        selected = settings.resolve({"user": self.user})["components"]
        self.assertEqual(selected, ["banner", "intro", "activity", "metrics", "projects", "recent", "footer"])
        self.assertEqual(settings.resolve(settings.resolve({"user": self.user})),
                         settings.resolve({"user": self.user}))

    def test_composition_order_shared_skill_assets_and_waypoint_anchors(self):
        order = ["status", "social", "waypoints", "stack_wall", "project_cards", "changelog", "skills"]
        raw = dict(user=self.user, components=order, skills=["react", "python", "vue", "git", "cpp"])
        files = build.render(raw, self.snapshot)
        self.assertEqual(files, build.render(raw, self.snapshot))
        page = files["README.md"]
        headings = ["status", "social", "stack_wall", "project_cards", "changelog"]
        self.assertEqual([m for m in re.findall(r'<a name="gitscape-(\w+)">', page)], headings)
        self.assertEqual([m for m in re.findall(r'<a href="#gitscape-(\w+)">', page)], headings)
        wall = page[page.index('name="gitscape-stack_wall"'):page.index('name="gitscape-project_cards"')]
        self.assertLess(wall.index("Web 与界面"), wall.index("编程语言"))
        self.assertLess(wall.index("react.svg"), wall.index("vue.svg"))
        self.assertEqual(len([p for p in files if p.startswith("assets/skills-compact/")]), 5)
        self.assertEqual(page.count('src="./assets/icons/react.svg"'), 2)

    def test_project_and_log_cards_reuse_legacy_pins_order_and_milestones(self):
        raw = dict(user=self.user, components=["projects", "recent", "project_cards", "changelog"],
                   pinned_projects=["spoon-knife", "Hello-World"])
        config = settings.resolve(raw)
        records = build.project_records(config, self.snapshot)
        featured, pins, events = projects.selection(records, config["pinned_projects"])
        self.assertEqual(pins, ["Spoon-Knife", "Hello-World"])
        files = build.render(raw, self.snapshot)
        for i, row in enumerate(featured, 1):
            card = ET.fromstring(files[f"assets/components/project_cards/{i:02d}-compact-light.svg"])
            self.assertTrue(card.findtext("{*}title").startswith(row["name"]))
            self.assertIn(f'https://github.com/{self.user}/{row["name"]}', files["README.md"])
        for i, event in enumerate(events, 1):
            card = ET.fromstring(files[f"assets/components/changelog/{i:02d}-dark.svg"])
            self.assertIn(event.date.strftime("%Y-%m-%d"), card.findtext("{*}title"))
            self.assertIn(event.url, files["README.md"])
        self.assertIn(f"公开快照 · {self.snapshot['date']}", files["README.md"])
        self.assertEqual(json.loads(files["snapshot.json"]), self.snapshot)

    def test_project_card_preserves_custom_art_and_links_without_svg_embedding(self):
        with TemporaryDirectory() as directory:
            icons = Path(directory)
            image = '<svg xmlns="http://www.w3.org/2000/svg"><title>Caller SVG</title></svg>'
            (icons / "Hello-World.svg").write_text(image, encoding="utf-8")
            raw = dict(user=self.user, components=["project_cards"], pinned_projects=["Hello-World"],
                       project_icons=["Hello-World"], project_motifs={"Hello-World": "pine"},
                       captions={"Hello-World": "<hello & world>"},
                       project_links={"Hello-World": {"label": "Try", "url": "https://example.org/?a=1&b=2"}})
            files = build.render(raw, self.snapshot, icon_dir=icons)
        self.assertEqual(files["assets/icons/Hello-World.svg"], image)
        self.assertIn('src="./assets/icons/Hello-World.svg"', files["README.md"])
        self.assertIn("https://example.org/?a=1&amp;b=2", files["README.md"])
        panel = files["assets/components/project_cards/01-light.svg"]
        self.assertIn("&lt;hello &amp; world&gt;", panel)
        self.assertNotIn("Caller SVG", panel)
        self.assertNotIn("assets/landscape/pine.svg", files)

    def test_empty_public_snapshot_has_honest_empty_views(self):
        files = build.render(dict(user="sample-dev", components=["project_cards", "changelog"]),
                             {"user": "sample-dev", "projects": [], "date": "2026-12-01"})
        self.assertIn("暂无公开自有项目", files["README.md"])
        self.assertIn("暂无公开项目动态", files["README.md"])
        self.assertFalse(any(path.startswith("assets/components/") for path in files))

    def test_project_only_new_collection_does_not_add_api_or_score_requests(self):
        with patch.object(projects, "read_public", return_value=([], {})) as public, \
                patch.object(data, "calendar") as cal, patch.object(data, "metrics") as metric:
            snapshot = data.collect(self.user, ["project_cards", "changelog", "projects"], pinned_projects=["Demo"])
        public.assert_called_once_with(self.user, pinned_projects=["Demo"])
        cal.assert_not_called()
        metric.assert_not_called()
        self.assertEqual(set(snapshot), {"user", "date", "projects"})

    def test_static_subsets_render_without_snapshot_data_or_network(self):
        for selected in (["social"], ["status"], ["stack_wall"], ["status", "social", "stack_wall"]):
            with self.subTest(selected=selected), patch.object(data, "collect", side_effect=AssertionError("network")):
                files = build.render(dict(user="sample-dev", components=selected, skills=["cpp"]), {"user": "sample-dev"})
            self.assertEqual(json.loads(files["snapshot.json"]), {"user": "sample-dev"})
            self.assertNotIn("assets/rank-snapshot.json", files)
            if "social" in selected:
                self.assertIn('href="https://github.com/sample-dev"', files["README.md"])
            if "status" in selected:
                self.assertIn("未设置状态", files["assets/components/status/note-light.svg"])
                self.assertIn("不是实时在线状态", files["README.md"])

    def test_local_status_and_social_escape_text_and_use_only_local_images(self):
        raw = dict(user=self.user, components=["status", "social"],
                   status={"title": "Working <&>", "note": "a <script> note", "motif": "moon"},
                   social_links=[{"label": 'A<&"', "url": "https://example.org/?a=1&b=2", "motif": "bridge"}])
        files = build.render(raw, {"user": self.user})
        page = files["README.md"]
        self.assertIn('href="https://example.org/?a=1&amp;b=2"', page)
        self.assertIn('A&lt;&amp;&quot;', page)
        for name, content in files.items():
            if name.endswith(".svg"):
                svg = ET.fromstring(content)
                self.assertFalse(any(el.tag.endswith(("script", "use", "image", "foreignObject")) for el in svg.iter()))
                self.assertFalse(any("href" in attr for el in svg.iter() for attr in el.attrib))
        self.assertIn("a &lt;script&gt; note", files["assets/components/status/note-light.svg"])
        self.assertNotIn("<script>", files["assets/components/status/note-light.svg"])

    def test_new_config_rejects_unsafe_links_and_invalid_status_before_fetch(self):
        entry = {"label": "Example", "url": "https://example.org/", "motif": "moon"}
        for invalid in (entry | {"url": "http://example.org"}, entry | {"url": "https://x:pw@example.org"},
                        entry | {"url": 'https://example.org/"x'}, entry | {"motif": "../moon"}):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "social_links"):
                settings.resolve(dict(user=self.user, social_links=[invalid]))
        with self.assertRaisesRegex(ValueError, "Duplicate social_links"):
            settings.resolve(dict(user=self.user, social_links=[entry, entry]))
        for invalid in ({"title": " "}, {"title": "a"*37}, {"title": "Hi", "note": "a\nb"},
                        {"title": "Hi", "motif": []}, {"title": "Hi", "online": True}):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "status"):
                settings.resolve(dict(user=self.user, status=invalid))
        with TemporaryDirectory() as directory:
            path = Path(directory) / "bad.toml"
            path.write_text('user="sample-dev"\n[status]\ntitle=" "\n', encoding="utf-8")
            with patch.object(data, "collect") as collect, patch("sys.argv", ["gitscape", "--config", str(path), "--live"]), \
                    redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                main()
            collect.assert_not_called()

    def test_cli_static_subset_and_dynamic_snapshot_boundary(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "profile").mkdir()
            (root / "profile/snapshot.json").write_text(json.dumps(self.snapshot), encoding="utf-8")
            (root / "profile.toml").write_text('user="new-owner"\n', encoding="utf-8")
            with patch.object(projects, "ROOT", root), patch.object(data, "collect") as collect, redirect_stdout(StringIO()), \
                    redirect_stderr(StringIO()):
                with patch("sys.argv", ["gitscape", "--components", "status,social,stack_wall", "--skills", "cpp", "--offline"]):
                    a = main()
                with patch("sys.argv", ["gitscape", "--components", "status,social,stack_wall", "--skills", "go", "--offline"]):
                    b = main()
                self.assertNotEqual(a, b)
                with patch("sys.argv", ["gitscape", "--components", "project_cards,changelog", "--offline"]), \
                        self.assertRaises(SystemExit):
                    main()
                collect.assert_not_called()

    def test_long_text_is_bounded_and_full_value_remains_accessible(self):
        long = "很长的项目描述" * 20
        files = build.render(dict(user=self.user, components=["status"], status={"title": "示例", "note": long[:80]}),
                             {"user": self.user})
        compact = ET.fromstring(files["assets/components/status/note-compact-light.svg"])
        self.assertIn(long[:80], compact.findtext("{*}title"))
        self.assertTrue(any("…" in node.text for node in compact.findall(".//{*}text")))
        for node in compact.findall(".//{*}text"):
            self.assertLessEqual(float(node.get("x")) + float(node.get("textLength")), 212)
        self.assertEqual(components.lines("ABC DEF", 100, 13), ["ABC DEF"])

    def test_long_chinese_and_emoji_project_name_stays_accessible(self):
        name = "开发群山 🧑‍💻 " + "测试很长的项目" * 12
        raw = dict(user=self.user, components=["project_cards"], pinned_projects=["Hello-World"],
                   names={"Hello-World": name})
        files = build.render(raw, self.snapshot)
        svg = ET.fromstring(files["assets/components/project_cards/01-compact-light.svg"])
        self.assertTrue(svg.findtext("{*}title").startswith(name))
        self.assertIn(name, files["README.md"])
        title = svg.findall(".//{*}text")[1].text
        self.assertTrue(title.endswith("…"))
        self.assertFalse(title[:-1].endswith("\u200d"))
        self.assertEqual(components.clusters("🧑‍💻"), ["🧑‍💻"])

    def test_component_gallery_reuses_real_sample_assets_and_has_no_external_requests(self):
        with patch.object(data, "collect", side_effect=AssertionError("gallery may not fetch")):
            first, second = catalog.component_gallery(), catalog.component_gallery()
        self.assertEqual(first, second)
        self.assertEqual(first.count("data:image/svg+xml;base64,"), 29)
        for key in ("status", "stack_wall", "project_cards", "changelog", "social"):
            self.assertIn(key, first)
        self.assertNotIn('src="https:', first)
        self.assertNotIn("<script", first)
