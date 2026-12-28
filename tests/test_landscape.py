"""Contracts for local artwork, portable project motifs and navigable section signs."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from gitscape import build, data, landscape, projects, settings
from gitscape.__main__ import main


class LandscapeKit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.example = json.loads((projects.ROOT / "profile/snapshot.json").read_text(encoding="utf-8"))
        cls.user = cls.example["user"]

    def test_each_bundled_mark_is_an_accessible_self_contained_pixel_drawing(self):
        self.assertEqual({p.stem for p in landscape.ART.glob("*.svg")}, landscape.MOTIFS)
        drawings = set()
        for key in landscape.MOTIFS:
            with self.subTest(key=key):
                svg = ET.parse(landscape.ART / f"{key}.svg").getroot()
                self.assertEqual(svg.get("viewBox"), "0 0 16 16")
                self.assertEqual(svg.get("role"), "img")
                self.assertTrue(svg.findtext("{*}title"))
                self.assertTrue(svg.findtext("{*}desc"))
                group = svg.find("{*}g")
                self.assertEqual(group.get("shape-rendering"), "crispEdges")
                self.assertEqual({p.tag.rsplit("}", 1)[-1] for p in group}, {"path"})
                self.assertGreaterEqual(len({p.get("fill") for p in group}), 3)
                self.assertFalse(any(p.tag.endswith(("image", "use", "script", "foreignObject")) for p in svg.iter()))
                drawings.add(tuple(p.get("d") for p in group))
        self.assertEqual(len(drawings), len(landscape.MOTIFS))

    def test_catalog_skill_cards_keep_icon_geometry_in_both_layouts(self):
        keys = sorted(p.stem for p in (settings.ART / "skills").glob("*.svg"))
        self.assertTrue({"python", "javascript", "kotlin", "githubactions", "cpp", "typescript", "rust", "go", "git", "docker"} <= set(keys))
        files = build.render(dict(user=self.user, components=["skills"], skills=keys), {"user": self.user})
        for key in keys:
            with self.subTest(key=key):
                wide = ET.fromstring(files[f"assets/icons/{key}.svg"])
                slim = ET.fromstring(files[f"assets/skills-compact/{key}.svg"])
                self.assertEqual(wide.get("viewBox"), "0 0 148 54")
                self.assertEqual(slim.get("viewBox"), "0 0 112 80")
                self.assertEqual([p.attrib for p in wide.find("{*}g")], [p.attrib for p in slim.find("{*}g")])
                self.assertEqual([t.text for t in wide.findall("{*}text")], [t.text for t in slim.findall("{*}text")])
                self.assertIn(f'<source media="(max-width: 389px)" srcset="./assets/skills-compact/{key}.svg">', files["README.md"])

    def test_project_motifs_casefold_copy_only_used_art_and_keep_custom_art_first(self):
        records = [dict(name=n, event=None, release=None, language=None, description="") for n in ("Example", "Tools", "Plain")]
        with TemporaryDirectory() as directory:
            icons = Path(directory)
            custom = '<svg xmlns="http://www.w3.org/2000/svg"><title>Caller artwork</title></svg>'
            (icons / "Example.svg").write_text(custom, encoding="utf-8")
            config = dict(user=self.user, components=["projects"], project_icons=["Example"],
                          project_motifs={"EXAMPLE": "pine", "TOOLS": "ferry", "Missing": "bridge"})
            files = build.render(config, self.example | {"projects": records}, icon_dir=icons)
        self.assertIn('src="./assets/icons/Example.svg"', files["README.md"])
        self.assertEqual(files["assets/icons/Example.svg"], custom)
        self.assertIn('src="./assets/landscape/ferry.svg"', files["README.md"])
        self.assertNotIn("assets/landscape/pine.svg", files)
        self.assertNotIn("assets/landscape/bridge.svg", files)
        self.assertIn("assets/landscape/pavilion.svg", files)  # projects section mark
        self.assertNotIn("assets/landscape/falls.svg", files)

    def test_bad_project_motifs_rejected_before_network(self):
        for bad in ([], {"Demo": "../bad"}, {"..": "pine"}, {"Foo": "pine", "foo": "falls"},
                    {42: "pine"}, {"demo": ["ferry"]}, {"demo/other": "ferry"}):
            with self.subTest(value=bad), self.assertRaisesRegex(ValueError, "project_motifs"):
                settings.resolve(dict(user="tester", project_motifs=bad))
        with TemporaryDirectory() as directory:
            config = Path(directory) / "bad.toml"
            config.write_text('user = "tester"\n[project_motifs]\nRepo = "not-a-motif"\n', encoding="utf-8")
            with patch("sys.argv", ["gitscape", "--config", str(config), "--live"]), \
                    patch.object(data, "collect") as fetch, redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                main()
            fetch.assert_not_called()

    def test_waypoints_follow_selected_sections_and_both_themes(self):
        selected = ["waypoints", "metrics", "projects", "activity"]
        files = build.render(dict(user=self.user, components=selected), self.example)
        page = files["README.md"]
        anchors = re.findall(r'<a href="#gitscape-(\w+)">', page)
        self.assertEqual(anchors, selected[1:])
        for section in anchors:
            self.assertEqual(page.count(f'name="gitscape-{section}"'), 1)
            motif, title, _ = landscape.SECTIONS[section]
            for mode in landscape.PAPER:
                sign = ET.fromstring(files[f"assets/waypoints/{section}-{mode}.svg"])
                self.assertEqual(sign.findtext("{*}title"), title)
                embedded = sign.find("{*}g/{*}g")
                self.assertEqual([p.get("d") for p in embedded],
                                 [p.get("d") for p in ET.fromstring(files[landscape.mark_path(motif)]).find("{*}g")])
            self.assertNotEqual(files[f"assets/waypoints/{section}-dark.svg"], files[f"assets/waypoints/{section}-light.svg"])
        subset = build.render(dict(user=self.user, components=["waypoints", "projects"]), self.example)
        self.assertNotIn('href="#gitscape-activity"', subset["README.md"])
        self.assertFalse(any("waypoints/activity" in path for path in subset))
        self.assertNotIn("waypoints", settings.resolve(dict(user="tester"))["components"])

    def test_standalone_cli_is_offline_and_uses_real_owner_destinations(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "profile").mkdir()
            (root / "profile/snapshot.json").write_text(json.dumps(self.example), encoding="utf-8")
            (root / "profile.toml").write_text('user="mock-owner"\n', encoding="utf-8")
            with patch.object(projects, "ROOT", root), patch.object(data, "collect") as fetch, \
                    patch("sys.argv", ["gitscape", "--components", "waypoints", "--offline"]), redirect_stdout(StringIO()):
                output = main()
            fetch.assert_not_called()
            page = (output / "README.md").read_text(encoding="utf-8")
            self.assertIn("https://github.com/mock-owner?tab=repositories", page)
            self.assertIn("https://github.com/users/mock-owner/contributions", page)
            self.assertNotIn('href="#', page)
            self.assertEqual(len(list((output / "assets").rglob("*.svg"))), 4)
