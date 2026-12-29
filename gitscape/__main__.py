"""Generate a profile from a GitHub username or a matching local snapshot."""
import argparse
import json
import os
import tomllib
from pathlib import Path
from urllib.error import HTTPError, URLError

from . import build, data, projects, settings
from .github import GitHubError


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, help="Use this TOML file and its sibling icons/ directory")
    parser.add_argument("--user", "--username", help="Override the login in profile.toml")
    parser.add_argument("--components", help="Comma-separated components, in display order")
    parser.add_argument("--skills", help="Comma-separated technology cards")
    parser.add_argument("--pinned-projects", help="Comma-separated repository names in featured order")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true", help="Refresh public data from GitHub")
    mode.add_argument("--offline", action="store_true", help="Require a matching local snapshot")
    args = parser.parse_args()
    root = projects.ROOT
    path = args.config or root / "profile.toml"
    icon_dir = path.parent / "icons" if args.config else settings.ART / "icons"
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        parser.error(f"Cannot read {path}: {error}")
    if args.user is not None:
        raw["user"] = args.user
    if args.components is not None:
        raw["components"] = [key.strip() for key in args.components.split(",")]
    if args.skills is not None:
        raw["skills"] = [key.strip() for key in args.skills.split(",")]
    if args.pinned_projects is not None:
        raw["pinned_projects"] = [key.strip() for key in args.pinned_projects.split(",")] if args.pinned_projects else []
    try:
        config = settings.resolve(raw, icon_dir=icon_dir)
    except ValueError as error:
        parser.error(str(error))
    user = config["user"]
    demo = root / "profile"
    example = json.loads((demo / "snapshot.json").read_text(encoding="utf-8"))
    # Never replace the tracked demo with another user's data or a partial build.
    custom = any(value is not None for value in (args.components, args.skills, args.pinned_projects))
    bundled = user == example["user"] and args.user is None and args.config is None and not custom
    target = demo if bundled else root / "output" / f"user-{user}"
    if args.config:
        target = target.with_name(target.name + "--configured")
    cache = target / "snapshot.json"
    if custom:
        suffix = "-".join(config["components"])
        if {"skills", "stack_wall"}.intersection(config["components"]):
            suffix += "--" + "-".join(config["skills"])
        if args.pinned_projects is not None:
            suffix += "--pinned"
        target = target.with_name(f"{target.name}--{suffix}")
        if (target / "snapshot.json").exists():
            cache = target / "snapshot.json"
    dynamic = settings.DYNAMIC.intersection(config["components"])
    if not dynamic:
        snapshot = {"user": user}
    elif args.offline or (bundled and not args.live):
        snapshot = (json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else example)
        required = {"activity": "days", "metrics": "commits"} | dict.fromkeys(projects.PROJECT_COMPONENTS, "projects")
        if snapshot["user"] != user or any(required[c] not in snapshot for c in dynamic):
            parser.error(f"No offline data for {user}. Run with --live first.")
    else:
        try:
            snapshot = data.collect(user, config["components"], pinned_projects=config["pinned_projects"])
        except GitHubError as error:
            parser.error(str(error))
        except HTTPError as error:
            hint = " Check API limits and GITHUB_TOKEN." if error.code in (403, 429) else ""
            parser.error(f"GitHub returned HTTP {error.code} for {user}.{hint}")
        except (URLError, TimeoutError) as error:
            parser.error(f"Could not reach GitHub for {user}: {error}")
    files = build.render(config, snapshot, icon_dir=icon_dir)
    build.write_profile(target, files)
    print(f"{user} | {len(files)} files")
    if "assets/rank-snapshot.json" in files:
        stats = json.loads(files["assets/rank-snapshot.json"])
        print(f"GitScape {stats['date']} · {stats['rank']} {stats['score']}/100")
    print(target / "preview.html")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            print(f"directory={target}", file=output)
    return target


if __name__ == "__main__":
    main()
