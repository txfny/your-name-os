"""The template ships empty. No one's personal history, dates, or gym brand."""
import os
import re

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT_EXT = (".py", ".yaml", ".md", ".json", ".js", ".html", ".sh")


def repo_files():
    for dirpath, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", ".venv", "tests", "__pycache__")]
        for f in files:
            if f.endswith(TEXT_EXT):
                yield os.path.join(dirpath, f)


def test_no_brand_gym_names():
    hits = [p for p in repo_files() if re.search(r"planet.fitness", open(p, encoding="utf-8").read(), re.I)]
    assert not hits, hits


def test_rules_have_no_dated_personal_notes():
    for name in ("progression.yaml", "readiness.yaml"):
        text = open(os.path.join(ROOT, "rules", name), encoding="utf-8").read()
        assert not re.search(r"as_of \d{4}-\d{2}-\d{2}|\b\d{1,2}/\d{1,2}/\d{2}\b", text), name


def test_rules_parse():
    for name in ("progression.yaml", "readiness.yaml", "cycle-phase.yaml"):
        yaml.safe_load(open(os.path.join(ROOT, "rules", name), encoding="utf-8"))


def test_no_sessions_shipped():
    assert not os.path.isdir(os.path.join(ROOT, "data", "sessions")) or not os.listdir(os.path.join(ROOT, "data", "sessions"))


def test_template_speaks_to_anyone():
    """No gendered pronouns for the user and no student-only framing. The one
    allowed 'her' is the credit line about who built the original."""
    allowed = ("tiffany built her version", "not hers, not a copy", "himself|themselves")
    hits = []
    # the product site tells the builder's own story and examples (maya, dev), so it's exempt
    site = {os.path.join(ROOT, "docs", "index.html"), os.path.join(ROOT, "docs", "site-body.html")}
    for p in repo_files():
        if p in site:
            continue
        for n, line in enumerate(open(p, encoding="utf-8"), 1):
            if any(a in line for a in allowed):
                continue
            if re.search(r"\b(she|her|hers|herself|she's|she'll)\b|\bgirl(s|ies)?\b|sophomore|semester", line, re.I):
                hits.append(f"{os.path.relpath(p, ROOT)}:{n}")
    assert not hits, hits


def test_ships_with_empty_working_weights_and_room():
    """The template starts empty on purpose. No one's logged weights or room data."""
    import json
    ww = json.load(open(os.path.join(ROOT, "data", "working-weights.json"), encoding="utf-8"))
    assert not ww.get("weights"), ww
    room = open(os.path.join(ROOT, "my_room", "room-data.js"), encoding="utf-8").read()
    assert "window.roomData = {};" in room, "room-data.js isn't the empty starter"
