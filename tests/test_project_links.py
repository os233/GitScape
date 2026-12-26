import tomllib
import unittest

from gitscape import build, projects, settings


LINK = {"label": "在线体验", "url": "https://sample-dev.github.io/DailyClock/"}


class ProjectLinks(unittest.TestCase):
    def test_showcase_prioritizes_a_single_action_and_preserves_all_events(self):
        config = settings.resolve(dict(user="sample-dev", pinned_projects=["Clock"], captions={"Clock": "A & B"},
                                       project_links={"clock": LINK}, project_layout="showcase"))
        records = []
        for name in ("Other", "Clock"):
            release = projects.Milestone(name, "发布 v1", f"https://github.com/sample-dev/{name}/releases/tag/v1",
                                         projects.event_date("2026-01-01T00:00:00Z"))
            records.append(dict(name=name, event=release, release=release, language="Python"))
        nav, recent = projects.render(config, records)
        self.assertLess(nav.index(">Clock</a>"), nav.index(">Other</a>"))
        self.assertIn('在线体验 ↗</a><br>\n  A &amp; B', nav)
        self.assertNotIn("/Clock/releases/", nav)
        self.assertIn("/Other/releases/", nav)
        self.assertIn("Python", nav)
        self.assertNotIn("置顶", nav)
        self.assertNotIn("01/01", nav)
        self.assertEqual(recent, projects.render(config | {"project_layout": "detailed"}, records)[1])

    def test_unknown_layout_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "project_layout"):
            settings.resolve(dict(user="sample-dev", project_layout="other"))

    def test_profile_link_follows_repo_and_leaves_milestones_alone(self):
        raw = tomllib.loads("""
            user = "sample-dev"
            components = ["projects", "recent"]
            pinned_projects = ["DailyClock"]
            [profiles.sample-dev.project_links]
            DAILYclock = { label = "在线体验", url = "https://sample-dev.github.io/DailyClock/" }
        """)
        event = dict(repo="DailyClock", title="发布 v1", date="2026-12-01T09:00:00Z",
                     url="https://github.com/sample-dev/DailyClock/releases/tag/v1")
        snapshot = dict(user="sample-dev", projects=[dict(name="DailyClock", event=event, release=event)])
        files = build.render(settings.resolve(raw), snapshot)
        action = ' · <a href="https://sample-dev.github.io/DailyClock/">在线体验 ↗</a>'
        page = files["README.md"]
        self.assertIn('>DailyClock</a></strong>' + action + ' <sub>置顶</sub> <sub>12/01</sub>', page)
        self.assertEqual(page.count(action), 1)
        self.assertIn(action, files["preview.html"])
        self.assertEqual(page.replace(action, ""), build.render(raw | {"profiles": {}}, snapshot)["README.md"])
        self.assertNotIn("在线体验", build.render(raw | {"user": "other"}, dict(
            user="other", projects=[dict(name="DailyClock", event=None, release=None)]))["README.md"])

    def test_labels_and_urls_are_escaped_without_adding_projects(self):
        links = {"clock": dict(label='查看 <b> & "试用"', url="https://example.org/a?x=1&y=2#intro"),
                 "missing": LINK}
        config = settings.resolve(dict(user="sample-dev", project_links=links))
        nav, recent = projects.render(config, [dict(name="Clock", event=None, release=None)])
        self.assertIn('<a href="https://example.org/a?x=1&amp;y=2#intro">'
                      '查看 &lt;b&gt; &amp; &quot;试用&quot; ↗</a>', nav)
        self.assertNotIn(LINK["url"], nav)
        self.assertNotIn("example.org", recent)

    def test_invalid_names_and_entries_fail_before_fetch(self):
        for links in ([], None, {"Clock": LINK, "clock": LINK}, {"../a": LINK}, {"": LINK},
                      {".": LINK}, {"..": LINK}, {1: LINK}, {"repo": LINK["url"]},
                      {"repo": {"url": LINK["url"]}}, {"repo": LINK | {"label": "  "}},
                      {"repo": LINK | {"label": "label\nnext"}}, {"repo": LINK | {"label": 1}}):
            with self.subTest(links=links), self.assertRaisesRegex(ValueError, "project_links"):
                settings.resolve(dict(user="sample-dev", project_links=links))

    def test_only_absolute_https_without_credentials_is_allowed(self):
        for url in (None, 42, "", "//example.org", "http://example.org", "javascript:alert(1)",
                    "https:///demo", "https://user@other.test", "https://user:pass@other.test",
                    "https://bad port", "https://[oops", "https://example.org:99999", "https://..",
                    "https://example.org/\nnext", "https://example.org\\evil", 'https://example.org/"test'):
            with self.subTest(url=url), self.assertRaisesRegex(ValueError, "project_links"):
                settings.resolve(dict(user="sample-dev", project_links={"repo": LINK | {"url": url}}))
