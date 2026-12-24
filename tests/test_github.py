import io
import json
import os
import unittest
from datetime import date
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

from gitscape import build, data, github, projects


TODAY = date(2026, 12, 25)
TOTALS = {"commits": 4080, "contribs": 6, "prs": 2, "issues": 3}


def response(value, **headers):
    result = MagicMock()
    result.__enter__.return_value.headers = headers
    result.__enter__.return_value.read.return_value = json.dumps(value).encode()
    return result


def aggregate(login="Example", totals=TOTALS):
    return {"data": {"user": {"login": login, "contributionsCollection": totals}}}


def failure(code, **headers):
    return HTTPError("https://api.github.com/graphql", code, "GitHub error", headers, io.BytesIO())


class Metrics(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"GITHUB_TOKEN": "test-only-credential"})
        env.start()
        self.addCleanup(env.stop)
        self.example = json.loads((projects.ROOT / "profile/snapshot.json").read_text(encoding="utf-8"))

    def test_one_authenticated_request_over_800_no_search(self):
        with patch.object(data, "calendar", return_value={}), \
                patch.object(projects, "read_public", return_value=([], {})) as repos, \
                patch.object(data, "search", side_effect=AssertionError("REST search")), \
                patch.object(github.OPENER, "open", return_value=response(aggregate())) as op:
            result = data.collect("example")
        repos.assert_called_once_with("example", pinned_projects=())
        op.assert_called_once()
        req = op.call_args.args[0]
        self.assertEqual(req.full_url, "https://api.github.com/graphql")
        self.assertEqual(req.get_method(), "POST")
        self.assertEqual(req.get_header("Authorization"), "Bearer test-only-credential")
        query = json.loads(req.data)
        self.assertEqual(query["variables"]["login"], "example")
        self.assertIn("totalRepositoriesWithContributedCommits", query["query"])
        self.assertEqual(result["metrics_source"], "graphql")
        self.assertEqual({k: result[k] for k in TOTALS}, TOTALS)
        self.assertNotIn("test-only-credential", json.dumps(result))

    def test_dates_zero_counts_and_snapshot_metadata(self):
        zeros = dict.fromkeys(TOTALS, 0)
        with patch.object(projects, "api", return_value=aggregate(totals=zeros)) as api:
            values = data.metrics("example", TODAY)
        variables = api.call_args.kwargs["body"]["variables"]
        self.assertEqual(variables["from"], "2025-12-25T00:00:00+08:00")
        self.assertEqual(variables["to"], "2026-12-24T23:59:59+08:00")
        self.assertEqual(values["contribs"], 0)
        stats = data.score(self.example | values, 1)
        self.assertEqual(stats["metrics_from"], "2025-12-25")
        self.assertEqual(stats["metrics_to"], "2026-12-24")

    def test_anonymous_only_retains_budget(self):
        os.environ.pop("GITHUB_TOKEN")
        with patch.object(data, "search", side_effect=[{"total_count": n} for n in (801, 9, 4)]) as search:
            values = data.metrics("example", TODAY)
        self.assertEqual(search.call_count, 3)
        self.assertEqual(values["metrics_source"], "rest")
        self.assertEqual((values["commits"], values["contribs"], values["prs"], values["issues"]),
                         (801, None, 9, 4))

    def test_bad_totals_or_wrong_user_are_rejected(self):
        for result in (aggregate(login="other"), {"data": {"user": None}}, aggregate(totals=None),
                       aggregate(totals={}), aggregate(totals=TOTALS | {"prs": False}),
                       aggregate(totals=TOTALS | {"issues": -1})):
            with self.subTest(result=result), patch.object(projects, "api", return_value=result):
                with self.assertRaises(github.GitHubError):
                    data.metrics("example", TODAY)

    def test_authenticated_chart_and_legacy_snapshot(self):
        config = {"user": self.example["user"]}
        legacy_data = {k: v for k, v in self.example.items() if not k.startswith("metrics_")}
        legacy = build.render(config, legacy_data)
        self.assertIn("公开提交搜索", legacy["README.md"])
        self.assertNotIn("metrics_source", json.loads(legacy["assets/rank-snapshot.json"]))
        updated = self.example | TOTALS | dict(metrics_source="graphql",
                                               metrics_from="2025-12-24", metrics_to="2026-12-23")
        files = build.render(config, updated)
        self.assertIn("GraphQL", files["README.md"])
        self.assertNotIn("公开提交搜索", files["README.md"])
        cards = [text for key, text in files.items() if key.startswith("assets/metrics-")]
        self.assertEqual(len(cards), 4)
        for card in cards:
            self.assertIn("近一年 PR", card)
            self.assertIn("近一年 Issue", card)
            self.assertNotIn("未统计", card)


class RateLimits(unittest.TestCase):
    def setUp(self):
        for mock in (patch.dict(github._reset_at, {}, clear=True),
                     patch.dict(os.environ, {"GITHUB_TOKEN": "test-only-credential"}),
                     patch.object(github.time, "time", return_value=1000)):
            mock.start()
            self.addCleanup(mock.stop)
        wait = patch.object(github.time, "sleep")
        self.sleep = wait.start()
        self.addCleanup(wait.stop)

    def test_no_silent_downgrade_for_permission_or_auth_errors(self):
        for code in (401, 403, 404):
            with self.subTest(code=code), patch.object(github.OPENER, "open", side_effect=failure(code)) as op:
                with self.assertRaises(HTTPError):
                    data.metrics("example", TODAY)
                op.assert_called_once()
        self.sleep.assert_not_called()

    def test_graphql_partial_data_is_not_a_success(self):
        errors = [{"type": "FORBIDDEN", "message": "sensitive text"}]
        with patch.object(github.OPENER, "open", return_value=response(aggregate() | {"errors": errors})) as op:
            with self.assertRaises(github.GitHubError) as raised:
                data.metrics("example", TODAY)
        self.assertNotIn("sensitive text", str(raised.exception))
        op.assert_called_once()
        self.sleep.assert_not_called()

    def test_graphql_http_200_rate_limit_and_reset(self):
        limited = response({"errors": [{"type": "RATE_LIMITED"}]},
                           **{"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1005"})
        with patch.object(github.OPENER, "open", side_effect=[limited, response(aggregate())]) as op:
            self.assertEqual(data.metrics("example", TODAY)["commits"], 4080)
            self.assertEqual(op.call_count, 2)
        self.sleep.assert_called_once_with(6)

    def test_last_successful_request_defers_only_the_same_bucket(self):
        last = response([], **{"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1003"})
        with patch.object(github.OPENER, "open", side_effect=[last, response({}), response([])]):
            projects.api("users/example/repos")
            projects.api("search/issues?q=example")
            self.sleep.assert_not_called()
            projects.api("repos/example/test/pulls")
        self.sleep.assert_called_once_with(4)

    def test_retry_after_and_bounded_retries(self):
        errors = [failure(429, **{"Retry-After": "4"}), failure(429)]
        with patch.object(github.OPENER, "open", side_effect=errors) as op:
            with self.assertRaises(HTTPError):
                projects.api("search/commits")
        self.assertEqual(op.call_count, 2)
        self.sleep.assert_called_once_with(4)

    def test_excessive_wait_aborts_immediately(self):
        with patch.object(github.OPENER, "open", side_effect=failure(403, **{"Retry-After": "121"})):
            with self.assertRaisesRegex(github.GitHubError, "wait budget"):
                projects.api("search/issues")
        self.sleep.assert_not_called()
