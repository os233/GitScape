"""Resolve profile settings before reading any remote data."""
import re
from pathlib import Path

from . import landscape
from .projects import FEATURED_LIMIT, REPO_NAME, project_links

USER = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?")
ART = Path(__file__).resolve().parents[1] / "art"
COMPONENTS = ("banner", "signature", "intro", "waypoints", "skills", "activity", "metrics", "projects", "recent", "footer")
DYNAMIC = {"activity", "metrics", "projects", "recent"}


def resolve(raw, *, icon_dir=ART / "icons"):
    user = raw.get("user")
    if not isinstance(user, str) or not USER.fullmatch(user) or "--" in user:
        raise ValueError("Invalid GitHub username")
    config = {"names": {}, "captions": {}, "project_icons": [], "skills": [], "pinned_projects": []}
    config.update(raw.get("profiles", {}).get(user.lower(), {}))
    config.update({k: v for k, v in raw.items() if k != "profiles"})
    if config.get("project_layout", "detailed") not in ("detailed", "showcase"):
        raise ValueError("Expected project_layout to be detailed or showcase")
    lines = config.setdefault("signature_lines", ["Hello, GitHub!", "Learning by building.", "One step at a time."])
    if not isinstance(lines, list) or len(lines) != 3 or any(
        not isinstance(line, str) or not re.fullmatch(r"[ -~]{1,29}", line) or not line.strip() for line in lines
    ):
        raise ValueError("Expected three signature_lines of 1-29 printable ASCII characters each")
    if "components" not in config:
        config["components"] = [
            c for c in COMPONENTS if c not in ("signature", "waypoints") and (c != "skills" or config["skills"])
        ]
    # A project icon must be a regular file directly inside the config's icons directory.
    icon_root = icon_dir.parent.resolve() / icon_dir.name
    icons = {p.stem for p in icon_dir.glob("*.svg")
             if REPO_NAME.fullmatch(p.stem) and p.stem not in {".", ".."}
             and p.is_file() and p.resolve() == icon_root / p.name}
    for key, allowed in (
        ("components", COMPONENTS),
        ("skills", {p.stem for p in (ART / "skills").glob("*.svg")}),
        ("project_icons", icons),
    ):
        items = config[key]
        if not isinstance(items, list) or any(not isinstance(v, str) or v not in allowed for v in items):
            raise ValueError(f"Invalid {key}. Choose from {', '.join(sorted(allowed))}")
        if len(items) != len(set(items)):
            raise ValueError(f"Duplicate entries in {key}")
    if set(map(str.casefold, config["project_icons"])).intersection(config["skills"]):
        raise ValueError("Project icon filenames conflict with selected skills")
    pins = config["pinned_projects"]
    if not isinstance(pins, list) or len(pins) > FEATURED_LIMIT or any(
        not isinstance(name, str) or not REPO_NAME.fullmatch(name) or name in {".", ".."} for name in pins
    ):
        raise ValueError(f"Invalid pinned_projects. Choose up to {FEATURED_LIMIT} repository names without owners")
    if len(set(map(str.casefold, pins))) != len(pins):
        raise ValueError("Duplicate entries in pinned_projects")
    motifs = config.get("project_motifs", {})
    if not isinstance(motifs, dict):
        raise ValueError("Expected project_motifs to map repository names to bundled motifs")
    normalized = {}
    for repo, motif in motifs.items():
        if (not isinstance(repo, str) or not REPO_NAME.fullmatch(repo) or repo in {".", ".."}
                or not isinstance(motif, str) or motif not in landscape.MOTIFS):
            raise ValueError("Invalid project_motifs: use a repository name and a bundled motif")
        if repo.casefold() in normalized:
            raise ValueError("Duplicate repository in project_motifs")
        normalized[repo.casefold()] = motif
    config["project_motifs"] = normalized
    project_links(config.get("project_links", {}))
    if not config["components"]:
        raise ValueError("Choose at least one component")
    if "skills" in config["components"] and not config["skills"]:
        raise ValueError("Select at least one skill in profile.toml")
    return config
