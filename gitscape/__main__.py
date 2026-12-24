"""Build the isolated profile, offline by default."""
import argparse
import json
import tomllib

from . import build, data, projects


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Refresh public inputs from GitHub")
    args = parser.parse_args()
    target = projects.ROOT / "profile"
    config = tomllib.loads((projects.ROOT / "profile.toml").read_text(encoding="utf-8"))
    if not build.USER.fullmatch(config["user"]):
        parser.error("Invalid GitHub username")
    snapshot = (data.collect(config["user"]) if args.live else
                json.loads((target / "snapshot.json").read_text(encoding="utf-8")))
    files = build.render(config, snapshot)
    build.write_profile(target, files)
    stats = json.loads(files["assets/rank-snapshot.json"])
    print(f"{stats['user']} {stats['date']} | {len(files)} files | GitScape {stats['rank']} {stats['score']}/100")
    print(target / "preview.html")


if __name__ == "__main__":
    main()
