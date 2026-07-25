"""
Save session — writes session data to LOCAL JSON files (the source of truth).

{{YOUR_NAME}} OS is local-first: every session is written to
`data/sessions/{date}-session.json`. If Supabase happens to be enabled it's
also mirrored there, best-effort — but a Supabase failure NEVER blocks a save
and never raises. After saving, run `python3 my_room/build_room.py` to refresh
the room + working-weights (the coach does this per CLAUDE.md).
"""

import json
import os

from .supabase_client import supabase_enabled, get_client

_SESSIONS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "data", "sessions",
)


def _mirror_snapshot_to_supabase(snapshot: dict) -> None:
    if not supabase_enabled():
        return
    try:
        client = get_client()
        client.table("snapshots").upsert({
            "date": snapshot["date"],
            "hrv_ms": snapshot.get("hrv_ms"),
            "rhr_bpm": snapshot.get("rhr_bpm"),
            "sleep_hours": snapshot.get("sleep_hours"),
            "energy": snapshot.get("energy"),
            "mood": snapshot.get("mood"),
            "symptom_load": snapshot.get("symptom_load"),
            "breath_location": snapshot.get("breath_location"),
            "equipment": snapshot.get("equipment"),
            "notes": snapshot.get("notes"),
        }, on_conflict="date").execute()
    except Exception:
        pass  # never block on Supabase


def save_snapshot(snapshot: dict) -> dict:
    """Snapshots live inside the session JSON locally; this is a graceful no-op
    that also mirrors to Supabase if enabled. Always succeeds."""
    _mirror_snapshot_to_supabase(snapshot)
    return {"saved": True, "store": "local", "date": snapshot.get("date")}


def save_session_log(session: dict) -> dict:
    """Write the full session dict to data/sessions/{date}-session.json.
    Mirrors to Supabase if enabled (best-effort). Returns the local path."""
    sdate = session.get("date")
    if not sdate:
        return {"saved": False, "error": "session has no 'date'"}

    os.makedirs(_SESSIONS_DIR, exist_ok=True)
    path = os.path.join(_SESSIONS_DIR, f"{sdate}-session.json")
    with open(path, "w") as fh:
        json.dump(session, fh, ensure_ascii=False, indent=2)

    exercises_saved = len(session.get("exercises", []))

    # Best-effort Supabase mirror — failures are swallowed.
    mirrored = False
    if supabase_enabled():
        try:
            client = get_client()
            log_result = client.table("logs").insert({
                "session_type": session.get("session_type"),
                "overall_rpe": session.get("overall_rpe"),
                "notes": session.get("notes"),
                "readiness_tier": session.get("readiness_tier"),
            }).execute()
            log_id = log_result.data[0]["id"] if log_result.data else None
            for ex in session.get("exercises", []):
                client.table("exercise_history").insert({
                    "log_id": log_id,
                    "date": sdate,
                    "exercise_name": ex.get("name"),
                    "load_used": ex.get("load_used") or ex.get("load"),
                    "reps_completed": ex.get("reps_completed"),
                    "notes": ex.get("notes"),
                }).execute()
            mirrored = True
        except Exception:
            mirrored = False

    return {
        "saved": True,
        "store": "local",
        "path": path,
        "exercises_saved": exercises_saved,
        "supabase_mirrored": mirrored,
        "date": sdate,
        "reminder": "run `python3 my_room/build_room.py` to refresh the room + working weights",
    }
