"""
cadence.py — "what is today?" answered by code, not by vibes.

The weekly template in rules/cadence.yaml says what each day's one block is.
Guardrails (how many applications may go out this week, how many can be in
flight at once) are computed here too, because a cap the model can talk itself
out of isn't a cap.
"""

from datetime import date, timedelta

from .store import load_rules

DAY_NAMES = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def week_bounds(target: date) -> tuple:
    """Monday and Sunday of the week containing `target`."""
    monday = target - timedelta(days=target.weekday())
    return monday, monday + timedelta(days=6)


def day_block(target: date) -> dict:
    rules = load_rules("cadence")
    day_name = DAY_NAMES[target.weekday()]
    day = (rules.get("week") or {}).get(day_name, {})
    monday, sunday = week_bounds(target)
    return {
        "date": target.isoformat(),
        "day": day_name,
        "block": day.get("block", "off"),
        "intent": day.get("intent", ""),
        "typical_minutes": day.get("typical_minutes", 0),
        "is_off_day": day.get("block") == "off",
        "week_start": monday.isoformat(),
        "week_end": sunday.isoformat(),
    }


def _applied_on(app: dict) -> str | None:
    return app.get("applied_on")


def guardrails(applications: list, target: date) -> dict:
    """Where this week stands against the caps in rules/cadence.yaml.

    `over_cap` is not a scolding — it means the honest answer to "should I fire
    off three more tonight?" is no, and the loop should say so plainly.
    """
    rules = load_rules("cadence").get("guardrails", {})
    monday, sunday = week_bounds(target)
    max_new = rules.get("max_new_applications_per_week", 8)
    max_active = rules.get("max_active_applications", 20)

    new_this_week = [
        app for app in applications
        if _applied_on(app) and monday.isoformat() <= _applied_on(app) <= sunday.isoformat()
    ]
    active = [app for app in applications if app.get("stage") not in (None, "closed")]

    return {
        "week_start": monday.isoformat(),
        "week_end": sunday.isoformat(),
        "applications_this_week": len(new_this_week),
        "max_new_applications_per_week": max_new,
        "room_left_this_week": max(0, max_new - len(new_this_week)),
        "active_applications": len(active),
        "max_active_applications": max_active,
        "over_cap": len(new_this_week) >= max_new or len(active) >= max_active,
        "reason": (
            "Week is full — the cap exists so follow-up quality survives."
            if len(new_this_week) >= max_new else
            "Too many in flight to follow up on properly — advance or close some first."
            if len(active) >= max_active else
            "Room to apply."
        ),
    }


def drift_check(applications: list, target: date) -> dict:
    """How long since the loop heard anything at all.

    Drift is information, not failure. Long gaps usually mean life happened or
    the search got heavy — the right response is a check-in, never a streak
    counter or a guilt trip.
    """
    rules = load_rules("cadence").get("guardrails", {})
    threshold = rules.get("drift_days_before_checkin", 10)

    touches = []
    for app in applications:
        for touch in app.get("touches", []):
            if touch.get("at"):
                touches.append(touch["at"])
        if app.get("last_touch"):
            touches.append(app["last_touch"])

    if not touches:
        return {"drifted": False, "days_since_last_touch": None,
                "note": "Nothing logged yet — the loop is new, not behind."}

    last = max(touches)
    days = (target - date.fromisoformat(last)).days
    return {
        "drifted": days >= threshold,
        "days_since_last_touch": days,
        "last_touch": last,
        "threshold_days": threshold,
        "note": (
            f"{days} days quiet. Worth a warm check-in, not a catch-up sprint."
            if days >= threshold else "Recently active."
        ),
    }
