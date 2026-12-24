import unittest
from urllib.error import HTTPError, URLError
from unittest.mock import patch
from gitscape import projects

CONFIG = {"user": "sample-dev", "project_icons": ["pixel-art"], "names": {"demo-notes": "Demo Notes"},
          "captions": {"pixel-art": "像素画编辑器"}}


def render(feeds):
    return projects.render(CONFIG, projects.digest("sample-dev", feeds))


def metadata(name, **kwargs):
    return {
        "name": name, "full_name": f"sample-dev/{name}", "private": False,
        "fork": False, "archived": False, "default_branch": "main",
        "language": "Python", "description": "Example", **kwargs,
    }


def fixture():
    feeds = {
        "demo-notes": {
            "pulls": [
                {"number": 9, "title": "chore: automation", "merged_at": "2026-12-13T23:00:00Z",
                 "user": {"type": "Bot"}},
                {"number": 8, "title": "user closed without merging", "merged_at": None},
                {"number": 7, "title": "fix(core): Keep <script> out & text intact",
                 "merged_at": "2026-12-13T03:00:00Z", "user": {"type": "User"}},
            ],
            "releases": [],
        },
        "DailyClock": {"pulls": [], "releases": [
            {"tag_name": "draft-tag", "draft": True, "published_at": "2026-12-14T20:00:00Z"},
            {"tag_name": "v0.2.1", "published_at": "2026-12-01T09:00:00Z", "prerelease": False},
        ]},
        "pixel-art": {"pulls": [], "releases": [
            {"tag_name": "preview/v0.1", "published_at": "2026-12-13T20:00:00Z", "prerelease": True},
        ]},
    }
    for name, feed in feeds.items():
        feed["metadata"] = metadata(name)
        feed["commits"] = []
    return feeds


def commit(sha, title, date, login="sample-dev"):
    return {
        "sha": sha * 40, "author": {"login": login}, "committer": None,
        "commit": {"message": title, "author": {"date": date}, "committer": {"date": date}},
    }


class ProjectUpdates(unittest.TestCase):
    def test_filters_sorts_escapes_and_labels(self):
        nav, recent = render(fixture())
        self.assertLess(nav.index("pixel-art"), nav.index("Demo Notes"))
        self.assertLess(nav.index("Demo Notes"), nav.index("DailyClock"))
        self.assertIn("<sub>12/14</sub>", nav)
        self.assertEqual(recent.count("<li>"), 3)
        self.assertIn("预发布 preview/v0.1", recent)
        self.assertIn("预发布 preview/v0.1", nav)
        self.assertIn("assets/icons/pixel-art.svg", nav)
        self.assertIn("Python · 像素画", nav)
        self.assertIn("/releases/tag/preview%2Fv0.1", recent)
        self.assertIn("/pull/7", recent)
        self.assertIn("Keep &lt;script&gt; out &amp; text intact", recent)
        self.assertNotIn("fix(core)", recent)
        self.assertNotIn("draft-tag", recent)
        self.assertNotIn("closed without merging", recent)
        self.assertNotIn("automation", recent)

    def test_nav_keeps_project_without_milestones(self):
        feed = fixture()
        feed["pixel-art"]["releases"] = []
        nav, recent = render(feed)
        self.assertIn(">pixel-art</a>", nav)
        self.assertNotIn(">pixel-art</strong>", recent)

    def test_new_repos_and_meaningful_updates(self):
        feed = fixture()
        feed["new-project"] = {
            "metadata": metadata("new-project", language="TypeScript",
                                 description="New <project> & notes", created_at="2026-12-10T00:00:00Z"),
            "pulls": [], "releases": [],
            "commits": [commit("a", "bot cache update", "2026-12-15T00:00:00Z", "github-actions[bot]"),
                        commit("b", "New feature", "2026-12-14T00:00:00Z")],
        }
        nav, recent = render(feed)
        self.assertLess(nav.index("new-project"), nav.index("pixel-art"))
        self.assertIn("TypeScript · New &lt;project&gt; &amp; notes", nav)
        self.assertNotIn("assets/icons/new-project.svg", nav)
        self.assertIn("New feature", recent)
        self.assertNotIn("bot cache update", recent)
        self.assertIn("/commit/" + "b" * 40, recent)

    def test_discovery_excludes_private_forks_archived_self_and_wrong_owner(self):
        rows = [metadata("sample-dev"), metadata("private", private=True),
                metadata("fork", fork=True), metadata("archived", archived=True),
                metadata("foreign", full_name="other/foreign"), metadata("new")]
        with patch.object(projects, "api", side_effect=[rows, [], [], []]) as api:
            feeds = projects.read_public("sample-dev")[1]
            self.assertEqual(list(feeds), ["new"])
            self.assertEqual(api.call_count, 4)
            self.assertTrue(all("repos/sample-dev/new/" in call.args[0] for call in api.call_args_list[1:]))

    def test_pagination_new_empty_repository_and_limits(self):
        ignored = [metadata(f"fork-{i}", fork=True) for i in range(100)]
        new = metadata("just-created", created_at="2026-12-22T00:00:00Z")
        with patch.object(projects, "api", side_effect=[ignored, [new], [], [], []]) as api:
            feeds = projects.read_public("sample-dev")[1]
            self.assertIn("page=2", api.call_args_list[1].args[0])
        nav, recent = render(feeds)
        self.assertIn("just-created", nav)
        self.assertIn("创建仓库", recent)
        feed = {f"repo-{i}": {"metadata": metadata(f"repo-{i}", created_at="2026-12-22T00:00:00Z"),
                "pulls": [], "releases": [], "commits": []} for i in range(20)}
        nav, recent = render(feed)
        self.assertEqual(nav.count("<strong>"), projects.FEATURED_LIMIT)
        self.assertEqual(recent.count("<li>"), projects.RECENT_LIMIT)
        with patch.object(projects, "api", side_effect=[[x["metadata"] for x in feed.values()]] + [[]] * 36):
            repos, feeds = projects.read_public("sample-dev")
        self.assertEqual(len(repos), 20)
        self.assertEqual(len(feeds), 12)

    def test_pins_reserve_slots_only_for_eligible_repos(self):
        rows = [metadata(f"repo-{i:02}", pushed_at=f"2026-12-{i:02}T00:00:00Z") for i in range(1, 15)]
        rows.extend([metadata("private", private=True), metadata("archived", archived=True),
                     metadata("fork", fork=True), metadata("sample-dev")])
        pins = ["missing", "private", "fork", "archived", "sample-dev", "Repo-01"]
        with patch.object(projects, "api", side_effect=[rows] + [[]] * 36) as api:
            repos, feeds = projects.read_public("sample-dev", pinned_projects=pins)
        self.assertEqual(len(repos), 14)
        self.assertEqual(set(feeds), {"repo-01"} | {f"repo-{i:02}" for i in range(4, 15)})
        self.assertEqual(api.call_count, 37)

    def test_featured_pins_fill_gaps_without_reordering_recent(self):
        feeds = fixture()
        for i in range(5):
            feeds[f"new-{i}"] = dict(metadata=metadata(f"new-{i}", created_at=f"2026-12-2{i}T00:00:00Z"),
                                     pulls=[], releases=[], commits=[])
        feeds["quiet"] = dict(metadata=metadata("quiet"), pulls=[], releases=[], commits=[])
        records = projects.digest("sample-dev", feeds)
        config = CONFIG | {"pinned_projects": ["quiet", "missing", "dailyclock", "new-3"]}
        nav, recent = projects.render(config, records)
        self.assertEqual(recent, render(feeds)[1])
        self.assertEqual(nav.count("置顶"), 3)
        self.assertEqual(nav.count("<strong>"), 6)
        order = ["quiet", "DailyClock", "new-3", "new-4", "new-2", "new-1"]
        positions = [nav.index(f"/sample-dev/{name}\"") for name in order]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn("new-0", nav)
        self.assertNotIn("missing", nav)

    def test_disabled_pulls_skip_only_pulls(self):
        row = metadata("no-pr", has_pull_requests=False)
        human = commit("e", "Still maintained", "2026-12-20T00:00:00Z")
        with patch.object(projects, "api", side_effect=[[row], [], [human]]) as api:
            _, feeds = projects.read_public("sample-dev")
        paths = [call.args[0].split("?")[0] for call in api.call_args_list]
        self.assertEqual(paths[1:], ["repos/sample-dev/no-pr/releases", "repos/sample-dev/no-pr/commits"])
        self.assertIn("Still maintained", render(feeds)[1])

    def test_unexpected_pulls_404_stops_refresh(self):
        error = HTTPError("https://api.github.com", 404, "Not found", {}, None)
        with patch.object(projects, "api", side_effect=[[metadata("normal")], error]):
            with self.assertRaises(HTTPError):
                projects.read_public("sample-dev")

    def test_empty_repo_conflict_is_creation_not_failure(self):
        row = metadata("empty", created_at="2026-12-22T00:00:00Z")
        empty = HTTPError("https://api.github.com", 409, "Conflict", {}, None)
        with patch.object(projects, "api", side_effect=[[row], [], [], empty]):
            feeds = projects.read_public("sample-dev")[1]
        self.assertIn("创建仓库", render(feeds)[1])

    def test_bot_history_pages_find_latest_human_commit(self):
        row = metadata("busy", created_at="2026-01-01T00:00:00Z")
        bots = [commit("a", "automated cache", "2026-12-22T00:00:00Z",
                       "github-actions[bot]")] * 100
        human = commit("b", "real improvement", "2026-12-20T00:00:00Z")
        with patch.object(projects, "api", side_effect=[[row], [], [], bots, [human]]) as api:
            feeds = projects.read_public("sample-dev")[1]
        self.assertIn("&page=2", api.call_args_list[-1].args[0])
        nav, recent = render(feeds)
        self.assertIn("real improvement", recent)
        self.assertIn("2026-12-20", recent)
        self.assertNotIn("automated cache", recent)
        self.assertNotIn("创建仓库", recent)

    def test_all_bot_nonempty_history_is_not_empty_repository(self):
        row = metadata("only-bots", created_at="2026-01-01T00:00:00Z")
        bots = [commit("a", "automated cache", "2026-12-22T00:00:00Z",
                       "github-actions[bot]")]
        with patch.object(projects, "api", side_effect=[[row], [], [], bots]):
            feeds = projects.read_public("sample-dev")[1]
        nav, recent = render(feeds)
        self.assertIn("only-bots", nav)
        self.assertNotIn("创建仓库", recent)
        self.assertNotIn("2026-01-01", recent)

    def test_history_scan_limit_preserves_existing_snapshot(self):
        row = metadata("busy", created_at="2026-01-01T00:00:00Z")
        bots = [commit("a", "automated cache", "2026-12-22T00:00:00Z",
                       "github-actions[bot]")] * 100
        with patch.object(projects, "api", side_effect=[[row], [], []] + [bots] * 5):
            with self.assertRaisesRegex(ValueError, "scan limit"):
                projects.read_public("sample-dev")

    def test_transient_network_request_retries_once(self):
        from unittest.mock import MagicMock
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"[]"
        with patch.dict("os.environ", {}, clear=True):
            with patch.object(projects.OPENER, "open", side_effect=[URLError("timeout"), response]) as op:
                self.assertEqual(projects.api("users/sample-dev/repos"), [])
                self.assertEqual(op.call_count, 2)
