"""Resolve profile settings before reading any remote data."""
import re
from pathlib import Path

USER = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?")
ART = Path(__file__).resolve().parents[1] / "art"
COMPONENTS = ("banner", "signature", "intro", "skills", "activity", "metrics", "projects", "recent", "footer")
DYNAMIC = {"activity", "metrics", "projects", "recent"}


def resolve(raw):
    user = raw["user"]
    if not isinstance(user, str) or not USER.fullmatch(user) or "--" in user:
        raise ValueError("Invalid GitHub username")
    # The bundled example belongs to one account. Never reuse it for another login.
    config = {"names": {}, "captions": {}, "project_icons": [], "skills": []}
    config.update(raw.get("profiles", {}).get(user.lower(), {}))
    config.update({k: v for k, v in raw.items() if k != "profiles"})
    if "components" not in config:
        config["components"] = [c for c in COMPONENTS if c != "signature" and (c != "skills" or config["skills"])]
    for key, allowed in (
        ("components", COMPONENTS),
        ("skills", {p.stem for p in (ART / "skills").glob("*.svg")}),
        ("project_icons", {p.stem for p in (ART / "icons").glob("*.svg")}),
    ):
        items = config[key]
        if not isinstance(items, list) or any(not isinstance(v, str) or v not in allowed for v in items):
            raise ValueError(f"Invalid {key}. Choose from {', '.join(sorted(allowed))}")
        if len(items) != len(set(items)):
            raise ValueError(f"Duplicate entries in {key}")
    if not config["components"]:
        raise ValueError("Choose at least one component")
    if "skills" in config["components"] and not config["skills"]:
        raise ValueError("Select at least one skill in profile.toml")
    return config
