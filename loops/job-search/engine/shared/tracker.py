"""
tracker.py — the pipeline itself.

Stages, follow-up dates, and stats are computed from rules/pipeline.yaml and the
touch history. Nothing here depends on remembering a conversation: if it isn't
in applications.json, it didn't happen.
"""

import re
from datetime import date, timedelta

from .store import load_rules
from .text import normalize_term


def _stage_config(stage_key: str) -> dict:
    for stage in load_rules("pipeline")["stages"]:
        if stage["key"] == stage_key:
            return stage
    raise ValueError(f"unknown stage '{stage_key}'")


def make_id(company: str, role: str, today: date) -> str:
    slug = f"{normalize_term(company)}-{normalize_term(role)}"
    slug = re.sub(r"-+", "-", slug).strip("-")[:48]
    return f"{slug}-{today.isoformat()}"


def _due_date(stage_key: str, from_day: date) -> str | None:
    sla = _stage_config(stage_key).get("sla_days")
    return (from_day + timedelta(days=sla)).isoformat() if sla else None


def add_application(applications: list, payload: dict, today: date) -> dict:
    """Create an entry. Duplicate company+role is refused — re-applying to the
    same req is almost always anxiety, not strategy."""
    company, role = payload["company"], payload["role"]
    stage = payload.get("stage", "researching")
    _stage_config(stage)

    for existing in applications:
        if (normalize_term(existing.get("company", "")) == normalize_term(company)
                and normalize_term(existing.get("role", "")) == normalize_term(role)
                and existing.get("stage") != "closed"):
            return {"created": False, "reason": "duplicate",
                    "detail": f"{company} — {role} is already in the pipeline at stage "
                              f"'{existing.get('stage')}'.",
                    "application": existing}

    entry = {
        "id": make_id(company, role, today),
        "company": company,
        "role": role,
        "url": payload.get("url"),
        "source": payload.get("source"),
        "stage": stage,
        "fit_score": payload.get("fit_score"),
        "fit_band": payload.get("fit_band"),
        "created_on": today.isoformat(),
        "applied_on": today.isoformat() if stage == "applied" else None,
        "last_touch": today.isoformat() if stage == "applied" else None,
        "next_action": payload.get("next_action") or _stage_config(stage).get("default_next_action"),
        "next_action_due": _due_date(stage, today),
        "contacts": payload.get("contacts", []),
        "notes": payload.get("notes", []),
        "touches": ([{"at": today.isoformat(), "kind": "applied", "note": "Applied."}]
                    if stage == "applied" else []),
        "history": [{"at": today.isoformat(), "from": None, "to": stage}],
        "close_reason": None,
    }
    applications.append(entry)
    return {"created": True, "application": entry}


def find(applications: list, application_id: str) -> dict | None:
    for app in applications:
        if app.get("id") == application_id:
            return app
    return None


def advance(applications: list, application_id: str, to_stage: str, today: date,
            close_reason: str | None = None, note: str | None = None) -> dict:
    app = find(applications, application_id)
    if not app:
        return {"ok": False, "error": f"no application '{application_id}'"}

    rules = load_rules("pipeline")
    allowed = rules["transitions"].get(app["stage"], [])
    if to_stage not in allowed:
        return {"ok": False, "error": f"'{app['stage']}' → '{to_stage}' isn't a legal move "
                                      f"(allowed: {allowed or 'none — this one is closed'})"}
    if to_stage == "closed":
        if close_reason not in rules["close_reasons"]:
            return {"ok": False, "error": f"closing needs a reason from {rules['close_reasons']}"}
        app["close_reason"] = close_reason

    app["history"].append({"at": today.isoformat(), "from": app["stage"], "to": to_stage})
    app["stage"] = to_stage
    app["last_touch"] = today.isoformat()
    if to_stage == "applied" and not app.get("applied_on"):
        app["applied_on"] = today.isoformat()
    app["next_action"] = _stage_config(to_stage).get("default_next_action")
    app["next_action_due"] = _due_date(to_stage, today)
    app["touches"].append({"at": today.isoformat(), "kind": "note",
                           "note": note or f"Moved to {to_stage}."})
    return {"ok": True, "application": app}


def log_touch(applications: list, application_id: str, kind: str, note: str, today: date) -> dict:
    app = find(applications, application_id)
    if not app:
        return {"ok": False, "error": f"no application '{application_id}'"}
    kinds = load_rules("pipeline")["touch_kinds"]
    if kind not in kinds:
        return {"ok": False, "error": f"touch kind must be one of {kinds}"}
    app["touches"].append({"at": today.isoformat(), "kind": kind, "note": note})
    app["last_touch"] = today.isoformat()
    app["next_action_due"] = _due_date(app["stage"], today)
    return {"ok": True, "application": app}


def followups(applications: list, today: date) -> dict:
    """What's actually due. Overdue is listed first because that's the only part
    that matters — and it stays short so it reads as a list, not a debt."""
    overdue, due_today, upcoming = [], [], []
    for app in applications:
        if app.get("stage") == "closed" or not app.get("next_action_due"):
            continue
        item = {
            "id": app["id"], "company": app["company"], "role": app["role"],
            "stage": app["stage"], "next_action": app.get("next_action"),
            "due": app["next_action_due"],
            "days_overdue": (today - date.fromisoformat(app["next_action_due"])).days,
        }
        if item["days_overdue"] > 0:
            overdue.append(item)
        elif item["days_overdue"] == 0:
            due_today.append(item)
        elif item["days_overdue"] >= -3:
            upcoming.append(item)

    overdue.sort(key=lambda x: x["days_overdue"], reverse=True)
    upcoming.sort(key=lambda x: x["due"])
    return {"overdue": overdue, "due_today": due_today, "upcoming": upcoming,
            "count": len(overdue) + len(due_today)}


def stats(applications: list) -> dict:
    """Conversion, not judgment. Rates are here so a bad week can be read as a
    bad week instead of a referendum on the person."""
    rules = load_rules("pipeline")
    by_stage = {stage["key"]: 0 for stage in rules["stages"]}
    reached = {stage["key"]: 0 for stage in rules["stages"]}
    close_reasons: dict = {}

    for app in applications:
        by_stage[app.get("stage", "researching")] = by_stage.get(app.get("stage", "researching"), 0) + 1
        for move in app.get("history", []):
            if move.get("to") in reached:
                reached[move["to"]] += 1
        if app.get("close_reason"):
            close_reasons[app["close_reason"]] = close_reasons.get(app["close_reason"], 0) + 1

    def rate(numerator: str, denominator: str) -> float | None:
        base = reached.get(denominator, 0)
        return round(100 * reached.get(numerator, 0) / base, 1) if base else None

    return {
        "total": len(applications),
        "by_stage": by_stage,
        "ever_reached": reached,
        "close_reasons": close_reasons,
        "conversion": {
            "applied_to_screen": rate("screen", "applied"),
            "screen_to_onsite": rate("onsite", "screen"),
            "onsite_to_offer": rate("offer", "onsite"),
        },
        "note": "Rates describe a market and a resume, not a person.",
    }
