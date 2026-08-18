#!/usr/bin/env python3
"""
loop_server.py — the job-search loop's deterministic engine.

Same spine as the coach engine one folder up: a tiny standard-library HTTP
server on localhost that owns everything which has to be exact — what today is,
what a role scores, what's overdue, and whether a tailored resume is honest.
Claude reasons; this decides what's true.

Start it:   bash engine/start-loop.sh
Health:     GET http://localhost:7072/api/health

Everything reads and writes plain JSON in ../data. Nothing leaves the machine.
"""

import json
import os
import sys
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from shared import cadence, fit, gates, stories, tailor, tracker
from shared.store import (load_applications, load_profile, load_stories,
                          save_applications, save_stories)

PORT = int(os.environ.get("LOOP_PORT", "7072"))


def _today(q: dict) -> date:
    return date.fromisoformat(q.get("date") or date.today().isoformat())


def _day(body: dict) -> date:
    return date.fromisoformat(body.get("date") or date.today().isoformat())


# ---- handlers ----------------------------------------------------------------

def h_health(q, body):
    return {"ok": True, "engine": "job-search loop", "port": PORT, "cloud": False}


def h_today(q, body):
    """The daily brief. One call, because the loop should never make her assemble
    her own status before she can start."""
    target = _today(q)
    apps = load_applications()
    profile = load_profile()
    return {
        "day": cadence.day_block(target),
        "guardrails": cadence.guardrails(apps, target),
        "drift": cadence.drift_check(apps, target),
        "followups": tracker.followups(apps, target),
        "pipeline": tracker.stats(apps),
        "ivg": gates.run_ivg(profile, apps, target),
    }


def h_profile(q, body):
    profile = load_profile()
    return {"profile": profile, "empty": not profile}


def h_followups(q, body):
    return tracker.followups(load_applications(), _today(q))


def h_pipeline_stats(q, body):
    return tracker.stats(load_applications())


def h_ivg(q, body):
    target = _today(q)
    return gates.run_ivg(load_profile(), load_applications(), target)


def h_stories(q, body):
    bank = stories.build_bank(load_profile())
    return stories.merge_written(bank, load_stories())


def h_fit(q, body):
    return fit.score_fit(load_profile(), body.get("jd", body))


def h_tailor(q, body):
    profile = load_profile()
    jd = body.get("jd", {})
    result = tailor.rank_bullets(profile, jd, per_role=int(body.get("per_role", 3)))
    result["fit"] = fit.score_fit(profile, jd)
    return result


def h_add_application(q, body):
    apps = load_applications()
    target = _day(body)
    result = tracker.add_application(apps, body, target)
    if result.get("created"):
        save_applications(apps)
    # Guardrails AFTER the write, so "room left" answers the question that
    # actually matters: is there room for the next one?
    result["guardrails"] = cadence.guardrails(apps, target)
    return result


def h_advance(q, body):
    apps = load_applications()
    result = tracker.advance(apps, body["id"], body["to_stage"], _day(body),
                             close_reason=body.get("close_reason"), note=body.get("note"))
    if result.get("ok"):
        save_applications(apps)
    return result


def h_log_touch(q, body):
    apps = load_applications()
    result = tracker.log_touch(apps, body["id"], body["kind"], body.get("note", ""), _day(body))
    if result.get("ok"):
        save_applications(apps)
    return result


def h_ovg(q, body):
    return gates.run_ovg(load_profile(), body)


def h_save_stories(q, body):
    payload = body.get("stories", [])
    save_stories(payload)
    return {"saved": True, "count": len(payload)}


def h_week_review(q, body):
    """Friday's block, computed. What moved, what's stale, what to close."""
    target = _day(body) if body else _today(q)
    apps = load_applications()
    monday, sunday = cadence.week_bounds(target)
    moved = []
    for app in apps:
        for move in app.get("history", []):
            if monday.isoformat() <= move.get("at", "") <= sunday.isoformat() and move.get("from"):
                moved.append({"company": app["company"], "role": app["role"],
                              "from": move["from"], "to": move["to"], "at": move["at"]})
    return {
        "week_start": monday.isoformat(),
        "week_end": sunday.isoformat(),
        "stage_changes": moved,
        "guardrails": cadence.guardrails(apps, target),
        "followups": tracker.followups(apps, target),
        "pipeline": tracker.stats(apps),
        "to_close": gates.run_ivg(load_profile(), apps, target)["gaps"],
    }


GET_ROUTES = {
    "health": h_health,
    "today": h_today,
    "profile": h_profile,
    "followups": h_followups,
    "pipeline-stats": h_pipeline_stats,
    "ivg": h_ivg,
    "stories": h_stories,
    "week-review": h_week_review,
}
POST_ROUTES = {
    "fit": h_fit,
    "tailor": h_tailor,
    "add-application": h_add_application,
    "advance": h_advance,
    "log-touch": h_log_touch,
    "ovg": h_ovg,
    "save-stories": h_save_stories,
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
    print(f"🧭 job-search loop engine running at http://localhost:{PORT}/api  (Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nbye ♡")
        server.shutdown()


if __name__ == "__main__":
    main()
