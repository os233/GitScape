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
        self.sample["projects"] = [dict(name="flow-ledger", language="Go", description="New & <mine>",
                                        event=None, release=None)]
        files = build.render(self.raw | {"user": "new-owner"}, self.sample)
        self.assertEqual(files, build.render({"user": "new-owner"}, self.sample))
        for text in files.values():
            self.assertNotRegex(text, "os233|流水账|做工具，也写笔记|Flow Ledger|数字花园|Keep what works")
        self.assertFalse(any("/icons/" in path for path in files))
        self.assertIn("github.com/new-owner/flow-ledger", files["README.md"])
        self.assertIn("New &amp; &lt;mine&gt;", files["README.md"])
        self.assertIn("未统计", files["assets/metrics-dark.svg"])

    def test_example_features_have_local_icons_and_chinese_captions(self):
        account = settings.resolve(self.raw | {"user": self.example["user"]})
        files = build.render(account, self.example)
        nav = files["README.md"].split("精选项目</h2>")[1].split("<details>")[0]
        self.assertEqual(nav.count("assets/icons/"), 6)
        self.assertEqual(nav.count("<sub>置顶</sub>"), 2)
        for row in self.example["projects"]:
            name = row["name"]
            self.assertIn(f"assets/icons/{name}.svg", files)
            self.assertRegex(account["captions"][name], "[一-鿿]")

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
                        dict(components=["oops"]), dict(skills=["../icons/ok-pp"])]:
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
