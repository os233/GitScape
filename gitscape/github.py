"""Bounded GitHub API requests. Never redirect or silently discard credentials."""
import json
import os
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = build_opener(NoRedirect())
MAX_WAIT = 120
# CLI process only. GitHub tracks search, core and GraphQL separately.
_reset_at = {}


class GitHubError(RuntimeError):
    """A GitHub error safe to report without printing request or response bodies."""


def _delay(headers):
    seconds = int(headers.get("Retry-After", "0"))
    if headers.get("X-RateLimit-Remaining") == "0" and headers.get("X-RateLimit-Reset"):
        seconds = max(seconds, int(headers["X-RateLimit-Reset"]) - int(time.time()) + 1)
    return seconds if seconds > 0 else 60


def _wait(seconds):
    if seconds > MAX_WAIT:
        raise GitHubError(f"GitHub quota reset in {seconds}s exceeds {MAX_WAIT}s wait budget")
    print(f"GitHub quota reached. Waiting {seconds}s.", flush=True)
    time.sleep(seconds)


def _graphql_limited(errors):
    return any(e.get("type") == "RATE_LIMITED" or "rate limit" in e.get("message", "").lower()
               for e in errors)


def api(path, *, body=None):
    token = os.getenv("GITHUB_TOKEN")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "GitScape"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = Request(f"https://api.github.com/{path}", headers=headers,
                  data=json.dumps(body).encode() if body is not None else None)
    resource = "graphql" if path == "graphql" else "search" if path.startswith("search/") else "core"
    bucket = (resource, bool(token))
    remaining = _reset_at.get(bucket, 0) - int(time.time()) + 1
    if remaining > 0:
        _wait(remaining)
    _reset_at.pop(bucket, None)

    for attempt in range(2):
        try:
            with OPENER.open(req, timeout=15) as response:
                meta = response.headers
                payload = response.read(8_000_001)
        except HTTPError as error:
            if attempt:
                raise
            if error.code in {500, 502, 503, 504}:
                continue
            if error.code not in {403, 429}:
                raise
            meta = error.headers
            if (error.code == 403 and meta.get("X-RateLimit-Remaining") != "0"
                    and not meta.get("Retry-After") and b"rate limit" not in error.read(4096).lower()):
                raise
            _wait(_delay(meta))
            continue
        except (URLError, TimeoutError):
            if attempt:
                raise
            continue

        if len(payload) > 8_000_000:
            raise ValueError("GitHub response larger than expected")
        result = json.loads(payload)
        # GraphQL can return partial data and quota errors with HTTP 200.
        if resource == "graphql" and result.get("errors"):
            if not attempt and _graphql_limited(result["errors"]):
                _wait(_delay(meta))
                continue
            raise GitHubError("GitHub GraphQL query failed. Check account, permissions and quota.")
        if meta.get("X-RateLimit-Remaining") == "0" and meta.get("X-RateLimit-Reset"):
            _reset_at[bucket] = int(meta["X-RateLimit-Reset"])
        return result
