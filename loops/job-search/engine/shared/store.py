"""
store.py — where the loop's truth lives.

Everything is a plain JSON file under `loops/job-search/data/`. No database, no
cloud, no account. The files ARE the source of truth; the model reads them, it
does not remember them.
"""

import json
import os
from typing import Any

import yaml

_ENGINE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOOP_DIR = os.path.dirname(_ENGINE_DIR)
DATA_DIR = os.path.join(LOOP_DIR, "data")
RULES_DIR = os.path.join(LOOP_DIR, "rules")

PROFILE_PATH = os.path.join(DATA_DIR, "profile.json")
APPLICATIONS_PATH = os.path.join(DATA_DIR, "applications.json")
STORIES_PATH = os.path.join(DATA_DIR, "stories.json")

_rules_cache: dict = {}


def load_rules(name: str) -> dict:
    """Read a YAML rule file (cached). `name` is the filename without .yaml."""
    if name not in _rules_cache:
        path = os.path.join(RULES_DIR, f"{name}.yaml")
        with open(path, "r", encoding="utf-8") as f:
            _rules_cache[name] = yaml.safe_load(f) or {}
    return _rules_cache[name]


def _read_json(path: str, default: Any) -> Any:
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read().strip()
        return json.loads(content) if content else default
    except (json.JSONDecodeError, OSError):
        return default


def _write_json(path: str, payload: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)  # atomic — a crash mid-write never eats the file


def load_profile() -> dict:
    return _read_json(PROFILE_PATH, {})


def save_profile(profile: dict) -> None:
    _write_json(PROFILE_PATH, profile)


def load_applications() -> list:
    return _read_json(APPLICATIONS_PATH, [])


def save_applications(applications: list) -> None:
    _write_json(APPLICATIONS_PATH, applications)


def load_stories() -> list:
    return _read_json(STORIES_PATH, [])


def save_stories(stories: list) -> None:
    _write_json(STORIES_PATH, stories)


def all_bullets(profile: dict) -> list:
    """Flatten every bullet in the profile into one list, each carrying its
    parent role. Bullet ids are the atoms of evidence — tailoring selects them,
    the integrity gate verifies against them."""
    out = []
    for section in ("experience", "leadership"):
        for role in profile.get(section, []):
            for bullet in role.get("bullets", []):
                out.append({
                    **bullet,
                    "section": section,
                    "org": role.get("org"),
                    "title": role.get("title"),
                    "start": role.get("start"),
                    "end": role.get("end"),
                })
    return out


def bullet_by_id(profile: dict, bullet_id: str) -> dict | None:
    for bullet in all_bullets(profile):
        if bullet.get("id") == bullet_id:
            return bullet
    return None
