#!/usr/bin/env python3
"""
coach_server.py — {{YOUR_NAME}} OS local coach engine.

Runs the SAME deterministic endpoints as the Azure Functions app, but with plain
Python (standard library only) — no Azure tooling, no Supabase, no login. The
contracts match exactly, so CLAUDE.md just points at http://localhost:7071/api.

Start it:   python3 coach_server.py      (run from the azure-functions/ folder)
Health:     GET http://localhost:7071/api/health

Everything reads/writes the local JSON under ../data. Stop with Ctrl-C.
"""

import json
import os
import sys
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

# Make `shared` / `functions` importable when run from this directory.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from shared.weekly_template import get_session_type
from shared.readiness import compute_readiness, compute_hrv_baseline, compute_rhr_baseline
from shared.ivg import run_ivg
from shared.ovg import run_ovg
from shared.working_weights import get_working_weights
from shared.save_session import save_snapshot, save_session_log
from shared.exercise_selection import select_exercises
from shared.post_workout_analysis import analyze_post_workout
from shared.review_plan import review_plan
from shared.apple_health import normalize_apple_health_payload
from shared.trend_brain import build_trend_digest
from functions.coach_pipeline import run_pre_session, run_post_session

PORT = int(os.environ.get("COACH_PORT", "7071"))
_SESSIONS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "sessions"
)


def _today() -> str:
    return date.today().isoformat()


# ---- handlers: each returns a JSON-serializable dict --------------------------

def h_session_type(q, body):
    return get_session_type(date.fromisoformat(q.get("date", _today())))


def h_readiness(q, body):
    snapshot = body
    target = date.fromisoformat(snapshot.get("date", _today()))
    baseline = compute_hrv_baseline(_SESSIONS_DIR, target)
    if snapshot.get("rhr_7day_avg") is None:
        snapshot["rhr_7day_avg"] = compute_rhr_baseline(_SESSIONS_DIR, target)
    return compute_readiness(snapshot, hrv_baseline=baseline)


def h_ivg(q, body):
    return run_ivg(date.fromisoformat(q.get("date", _today())))


def h_ovg(q, body):
    target = date.fromisoformat(body["date"])
    weights = get_working_weights()
    return run_ovg(body.get("session_plan", {}), target, weights.get("weights", {}))


def h_working_weights(q, body):
    return get_working_weights()


def h_exercise_selection(q, body):
    return select_exercises(
        target_date=date.fromisoformat(body["date"]),
        session_type=body.get("session_type", "strength"),
        focus=body.get("focus", "lower"),
        location=body.get("location", "home_gym"),
        working_weights=get_working_weights().get("weights", {}),
    )


def h_review_plan(q, body):
    return review_plan(
        exercise_plan=body["exercise_plan"],
        readiness_tier=body["readiness_tier"],
        location=body["location"],
        symptom_regions=body.get("symptom_regions", []),
        working_weights=get_working_weights().get("weights", {}),
        target_date=date.fromisoformat(body.get("date", _today())),
    )


def h_save_snapshot(q, body):
    return save_snapshot(body)


def _rebuild_room() -> bool:
    """Refresh working weights + the room right after a save, so it never depends
    on the AI remembering a second command (a reminder is not a control)."""
    import subprocess
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        r = subprocess.run([sys.executable, os.path.join(root, "my_room", "build_room.py")],
                           cwd=root, capture_output=True, text=True, timeout=60)
        return r.returncode == 0
    except Exception:
        return False


def h_save_session(q, body):
    result = save_session_log(body)
    if result.get("saved"):
        result["room_rebuilt"] = _rebuild_room()
        result.pop("reminder", None)
    return result


def h_pre_session(q, body):
    return run_pre_session(date.fromisoformat(body["date"]), body["snapshot"])


def h_post_workout_analysis(q, body):
    return analyze_post_workout(
        session_date=body["date"],
        apple_health=body.get("apple_health"),
        session_exercises=body.get("exercises", []),
        overall_rpe=body.get("overall_rpe"),
        morning_hrv=body.get("morning_hrv"),
    )


def h_apple_health_normalize(q, body):
    return normalize_apple_health_payload(body)


def h_trend_digest(q, body):
    try:
        lookback = int(q.get("lookback", "10"))
    except ValueError:
        lookback = 10
    return build_trend_digest(date.fromisoformat(q.get("date", _today())), lookback_days=lookback)


def h_post_session(q, body):
    result = run_post_session(body["session_data"], date.fromisoformat(body["date"]))
    result["room_rebuilt"] = _rebuild_room()
    return result


def h_health(q, body):
    return {"ok": True, "engine": "your-name-os local", "supabase": False}


GET_ROUTES = {
    "session-type": h_session_type,
    "ivg": h_ivg,
    "working-weights": h_working_weights,
    "trend-digest": h_trend_digest,
    "health": h_health,
}
POST_ROUTES = {
    "readiness": h_readiness,
    "ovg": h_ovg,
    "exercise-selection": h_exercise_selection,
    "review-plan": h_review_plan,
    "save-snapshot": h_save_snapshot,
    "save-session": h_save_session,
    "pre-session": h_pre_session,
    "post-workout-analysis": h_post_workout_analysis,
    "apple-health/normalize": h_apple_health_normalize,
    "post-session": h_post_session,
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # quieter logs
        pass

    def _send(self, code, payload):
        body = json.dumps(payload, default=str).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _route(self, table, has_body):
        parsed = urlparse(self.path)
        name = parsed.path[len("/api/"):] if parsed.path.startswith("/api/") else parsed.path.lstrip("/")
        fn = table.get(name)
        if not fn:
            return self._send(404, {"error": f"no route /api/{name}"})
        q = {k: v[0] for k, v in parse_qs(parsed.query).items()}
        body = {}
        if has_body:
            length = int(self.headers.get("Content-Length", 0) or 0)
            raw = self.rfile.read(length) if length else b""
            body = json.loads(raw or b"{}")
        try:
            self._send(200, fn(q, body))
        except Exception as e:
            self._send(500, {"error": str(e), "route": name})

    def do_GET(self):
        self._route(GET_ROUTES, has_body=False)

    def do_POST(self):
        self._route(POST_ROUTES, has_body=True)


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"🌿 {{YOUR_NAME}} OS coach engine running at http://localhost:{PORT}/api  (Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nbye ♡")
        server.shutdown()


if __name__ == "__main__":
    main()
