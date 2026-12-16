"""Saving a session must refresh working weights on its own. If it relies on the AI
remembering to run build_room.py, next week's plan prescribes stale loads.

Backs up and restores exactly the files build_room writes, so running the tests
never touches anything else you've changed (no git commands)."""
import json
import os
import shutil

import coach_server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SESS = os.path.join(ROOT, "data", "sessions")
WW = os.path.join(ROOT, "data", "working-weights.json")
GENERATED = [WW,
             os.path.join(ROOT, "my_room", "room-data.js"),
             os.path.join(ROOT, "my_room", "longview", "longview-data.js")]


def test_save_session_updates_working_weights():
    had_sessions = os.path.isdir(SESS)
    backup = {p: open(p, encoding="utf-8").read() for p in GENERATED if os.path.exists(p)}
    path = os.path.join(SESS, "2099-01-01-session.json")
    try:
        r = coach_server.h_save_session({}, {
            "date": "2099-01-01", "session_type": "strength", "readiness": {"tier": "HIGH"},
            "exercises": [{"name": "goblet_squat", "sets": 3, "reps": [10, 10, 10], "load": 25}],
        })
        assert r["saved"] and r["room_rebuilt"] is True
        weights = json.load(open(WW))["weights"]
        assert "goblet_squat" in weights, weights
    finally:
        if os.path.exists(path):
            os.remove(path)
        if not had_sessions:
            shutil.rmtree(SESS, ignore_errors=True)
        for p, text in backup.items():
            open(p, "w", encoding="utf-8").write(text)
