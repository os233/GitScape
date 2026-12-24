import contextlib
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import tomllib
import unittest
from unittest.mock import patch

from gitscape import build, data, projects, settings
from gitscape.__main__ import main


class PortableProfile(unittest.TestCase):
    def setUp(self):
        self.raw = tomllib.loads((projects.ROOT / "profile.toml").read_text(encoding="utf-8"))
        self.example = json.loads((projects.ROOT / "profile/snapshot.json").read_text(encoding="utf-8"))
        self.sample = self.example | dict(user="new-owner", projects=[], languages=[], contribs=None)

    def test_only_username_changed_isolates_every_file(self):
        self.raw["profiles"] = {self.example["user"]: {"intro": "Private example", "skills": ["kotlin"],
                                                        "pinned_projects": ["Hello-World"]}}
        self.sample["projects"] = [dict(name="Hello-World", language="Go", description="New & <mine>",
                                        event=None, release=None)]
        files = build.render(self.raw | {"user": "new-owner"}, self.sample)
        self.assertEqual(files, build.render({"user": "new-owner"}, self.sample))
        for text in files.values():
            self.assertNotIn(self.example["user"], text)
        self.assertFalse(any("/icons/" in path for path in files))
        self.assertIn("github.com/new-owner/Hello-World", files["README.md"])
        self.assertIn("New &amp; &lt;mine&gt;", files["README.md"])
        self.assertIn("未统计", files["assets/metrics-dark.svg"])

    def test_external_config_uses_its_own_icons_and_keeps_demo_intact(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "profile").mkdir()
            demo = root / "profile/snapshot.json"
            demo.write_text(json.dumps(self.example), encoding="utf-8")
            config = root / "caller repository" / "profile.toml"
            icons = config.parent / "icons"
            icons.mkdir(parents=True)
            icon = '<svg xmlns="http://www.w3.org/2000/svg"><path d="M1 2h3"/></svg>'
            (icons / "Hello-World.svg").write_text(icon, encoding="utf-8")
            config.write_text(
                'user = "other"\n[profiles.octocat]\nintro = "来自外部 & 主页"\n'
                'components = ["signature", "intro", "projects", "skills"]\n'
                'skills = ["python"]\nproject_icons = ["Hello-World"]\n'
                'signature_lines = ["A & B", "Two", "Three"]\n'
                'pinned_projects = ["Hello-World", "Spoon-Knife"]\n'
                '[profiles.octocat.captions]\nHello-World = "示例项目"\n', encoding="utf-8")
            args = ["gitscape", "--config", str(config), "--user", "octocat", "--offline"]
            with patch.object(projects, "ROOT", root), patch("sys.argv", args), \
                    patch.object(data, "collect", side_effect=AssertionError("Network")), \
                    contextlib.redirect_stdout(io.StringIO()):
                output = main()
            page = (output / "README.md").read_text(encoding="utf-8")
            self.assertTrue(output.is_relative_to(root / "output"))
            self.assertEqual(list((root / "profile").iterdir()), [demo])
            self.assertIn("来自外部 &amp; 主页", page)
            self.assertIn("示例项目", page)
            self.assertIn("A &amp; B Two Three", page)
            self.assertIn("A &amp; B", (output / "assets/signature-static.svg").read_text(encoding="utf-8"))
            self.assertEqual(page.count("<sub>置顶</sub>"), 2)
            self.assertEqual((output / "assets/icons/Hello-World.svg").read_text(encoding="utf-8"), icon)
            self.assertTrue((output / "assets/icons/python.svg").exists())

    def test_config_without_login_uses_action_owner_and_flag_overrides(self):
        with TemporaryDirectory() as directory, contextlib.redirect_stdout(io.StringIO()):
            root = Path(directory)
            (root / "profile").mkdir()
            (root / "profile/snapshot.json").write_text(json.dumps(self.example), encoding="utf-8")
            path = root / "custom.toml"
            path.write_text('components = ["projects"]\npinned_projects = ["repo"]\n'
                            '[profiles.new-owner]\nintro = "owner-specific"\n', encoding="utf-8")
            args = ["gitscape", "--config", str(path), "--user", "new-owner",
                    "--components", "intro,projects", "--pinned-projects", "other"]
            with patch.object(projects, "ROOT", root), patch("sys.argv", args), \
                    patch.object(data, "collect", return_value=self.sample) as fetch:
                output = main()
            fetch.assert_called_once_with("new-owner", ["intro", "projects"], pinned_projects=["other"])
            self.assertIn("owner-specific", (output / "README.md").read_text(encoding="utf-8"))

    def test_bad_external_config_fails_before_fetch(self):
        with TemporaryDirectory() as directory, patch.object(data, "collect") as fetch:
            config = Path(directory) / "profile.toml"
            for contents in [None, "[broken", 'intro = "no login"', 'project_icons = ["missing"]',
                             'project_icons = ["../escape"]', 'signature_lines = ["only one"]']:
                with self.subTest(contents=contents), patch("sys.argv", ["gitscape", "--config", str(config)]), \
                        contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    if contents is not None:
                        prefix = "" if contents.startswith("intro") else 'user = "new-owner"\n'
                        config.write_text(prefix + contents, encoding="utf-8")
                    main()
            fetch.assert_not_called()

    def test_external_icons_cannot_shadow_skills(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            icons = root / "icons"
            icons.mkdir()
            config = dict(user="new-owner", skills=["python"], project_icons=["Python"])
            (icons / "Python.svg").write_text("<svg/>", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "conflict"):
                settings.resolve(config, icon_dir=icons)

    def test_external_icon_symlink_cannot_escape(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            icons = root / "icons"
            icons.mkdir()
            outside = root / "outside.svg"
            outside.write_text("<svg/>", encoding="utf-8")
            try:
                (icons / "outside.svg").symlink_to(outside)
            except OSError as error:
                self.skipTest(str(error))
            with self.assertRaisesRegex(ValueError, "project_icons"):
                settings.resolve(dict(user="new-owner", project_icons=["outside"]), icon_dir=icons)

    def test_single_components_render_independently(self):
        for name in settings.COMPONENTS:
            with self.subTest(component=name):
                config = dict(user="new-owner", components=[name], skills=["python"])
                files = build.render(config, self.sample)
                self.assertNotIn("{{", files["README.md"])
                self.assertEqual("assets/rank-snapshot.json" in files, name == "metrics")
                for path in files:
                    if path.endswith(".svg"):
                        self.assertIn(path, files["README.md"])

    def test_personalization_and_order(self):
        config = dict(user="new-owner", intro="Hi <world>", skills=["kotlin", "python"],
                      components=["skills", "banner", "intro", "projects"])
        page = build.render(config, self.sample)["README.md"]
        self.assertLess(page.index("kotlin.svg"), page.index("python.svg"))
        self.assertLess(page.index("python.svg"), page.index("horizon.svg"))
        self.assertIn("Hi &lt;world&gt;", page)
        self.assertIn("暂无公开自有项目", page)

    def test_input_rejected_before_fetch(self):
        for login in ["", "a--b", "-me", "x" * 40, "a/b", "x\nfoo"]:
            with self.assertRaises(ValueError):
                settings.resolve({"user": login})
        for options in [dict(components=[]), dict(components=["footer"] * 2),
                        dict(components=["oops"]), dict(skills=["../icons/demo"])]:
            with self.assertRaises(ValueError):
                settings.resolve({"user": "new-owner", **options})

    def test_pins_are_account_scoped_and_validated(self):
        self.assertEqual(settings.resolve(self.raw | {"user": "new-owner"})["pinned_projects"], [])
        for pins in ("repo", [42], ["../other"], ["."], [".."], [""], ["foo", "Foo"], list("abcdefg")):
            with self.subTest(pins=pins), self.assertRaisesRegex(ValueError, "pinned_projects"):
                settings.resolve({"user": "new-owner", "pinned_projects": pins})

    def test_cli_first_fetch_cache_action_output_and_mismatch(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "profile").mkdir()
            demo = root / "profile/snapshot.json"
            demo.write_text(json.dumps(self.example), encoding="utf-8")
            (root / "profile.toml").write_text('user = "new-owner"\n', encoding="utf-8")
            report = root / "action-output"
            with patch.object(projects, "ROOT", root), patch.object(data, "collect", return_value=self.sample) as fetch, \
                    patch.dict(os.environ, GITHUB_OUTPUT=str(report)), contextlib.redirect_stdout(io.StringIO()):
                with patch("sys.argv", ["gitscape"]):
                    output = main()
                fetch.assert_called_once_with("new-owner", settings.resolve({"user": "new-owner"})["components"],
                                              pinned_projects=[])
                self.assertEqual(report.read_text(encoding="utf-8").strip(), f"directory={output}")
                self.assertEqual(json.loads(demo.read_text(encoding="utf-8")), self.example)
                with patch("sys.argv", ["gitscape", "--user", "new-owner", "--offline"]):
                    self.assertEqual(main(), output)
                with patch("sys.argv", ["gitscape", "--user", "other", "--offline"]), \
                        contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    main()
                with patch("sys.argv", ["gitscape", "--user", "x"*39, "--components", "banner"]):
                    banner = main()
                    self.assertIn("x"*39, (banner / "assets/horizon.svg").read_text(encoding="utf-8"))
                with patch("sys.argv", ["gitscape", "--components", "skills", "--skills", "python"]):
                    cards = main()
                    self.assertTrue((cards / "assets/icons/python.svg").exists())
                    self.assertFalse((cards / "assets/icons/kotlin.svg").exists())
                fetch.assert_called_once()
                with patch("sys.argv", ["gitscape", "--pinned-projects", "Demo, my-repo", "--live"]):
                    self.assertNotEqual(main(), output)
                self.assertEqual(fetch.call_args.kwargs["pinned_projects"], ["Demo", "my-repo"])

    def test_activity_does_not_query_search_or_repositories(self):
        with patch.object(data, "calendar", return_value=self.sample["days"]), \
                patch.object(projects, "api", side_effect=AssertionError("Unneeded API call")):
            snapshot = data.collect("new-owner", ["activity"])
        self.assertEqual(set(snapshot), {"user", "date", "days"})
        snapshot["date"] = self.sample["date"]
        files = build.render({"user": "new-owner", "components": ["activity"]}, snapshot)
        self.assertIn("assets/activity-light.svg", files)
