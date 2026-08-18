#!/usr/bin/env python3
"""selftest.py — proves the loop's deterministic parts still behave.

Runs entirely in memory against schemas/profile.example.json, so it never
touches anyone's real data. Run it after changing rules or engine code:

    python3 loops/job-search/tools/selftest.py
"""

import json
import os
import sys
from datetime import date

LOOP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(LOOP_DIR, "engine"))

from shared import cadence, fit, gates, stories, tailor, tracker  # noqa: E402

PASSED, FAILED = [], []


def check(label: str, condition: bool, detail: str = "") -> None:
    (PASSED if condition else FAILED).append(label)
    print(f"  {'✓' if condition else '✗'} {label}{'' if condition else f'  — {detail}'}")


def main() -> None:
    with open(os.path.join(LOOP_DIR, "schemas", "profile.example.json"), encoding="utf-8") as f:
        profile = json.load(f)
    profile.pop("_comment", None)
    today = date(2026, 8, 18)  # a Tuesday

    print("\ncadence")
    check("Tuesday is the applying block", cadence.day_block(today)["block"] == "applying")
    check("Saturday is off", cadence.day_block(date(2026, 8, 22))["is_off_day"] is True,
          "bare `off` in YAML parses as a boolean — it must stay quoted")
    full = [{"stage": "applied", "applied_on": "2026-08-18"} for _ in range(8)]
    check("week cap engages at 8", cadence.guardrails(full, today)["over_cap"] is True)
    check("empty week leaves room", cadence.guardrails([], today)["room_left_this_week"] == 8)

    print("\nfit")
    strong = fit.score_fit(profile, {
        "title": "Product Manager, AI Platform", "seniority": "product manager",
        "domains": ["agentic AI", "edge compute"], "skills": ["Agile", "SQL"],
        "location": "Austin, TX", "location_mode": "hybrid", "notes": "works on AI products"})
    check("a real match scores STRONG", strong["band"] == "STRONG", f"got {strong['score']}")
    check("one step up is the target",
          "one step up" in strong["breakdown"]["seniority_fit"]["detail"])
    skip = fit.score_fit(profile, {
        "title": "Enterprise Sales Executive", "seniority": "director",
        "domains": ["quota carrying sales"], "skills": ["Salesforce"],
        "location": "New York, NY", "location_mode": "onsite",
        "notes": "pure sales role, full-time onsite in another state"})
    check("a dealbreaker role scores SKIP", skip["band"] == "SKIP", f"got {skip['score']}")
    check("dealbreakers are reported", bool(skip["dealbreakers_hit"]))

    print("\ntailor")
    ranked = tailor.rank_bullets(profile, {
        "title": "Product Manager, AI Platform",
        "domains": ["agentic AI"], "skills": ["Kubernetes", "Agile"]})
    check("current role leads the evidence", ranked["roles"][0]["end"].lower() == "present")
    check("every bullet carries a source id",
          all(b["id"] for role in ranked["roles"] for b in role["lead_with"]))
    check("a skill with no bullet behind it is flagged",
          "Kubernetes" in ranked["uncovered_requirements"])
    check("a listed-but-undemonstrated skill is separated",
          "Agile" in ranked["listed_but_undemonstrated"])

    print("\nintegrity gate (the whole point)")
    honest = gates.run_ovg(profile, {"bullets": [{
        "source_id": "northwind-1",
        "text": "Owned enterprise agentic AI and edge compute proof-of-concept engagements, "
                "leading cross-functional teams across 3 to 5 month cycles and influencing $20M in pipeline."}]})
    check("an honest rewrite passes", honest["status"] in ("pass", "warn"), str(honest["errors"]))
    inflated = gates.check_integrity(profile, {"bullets": [{
        "source_id": "northwind-1", "text": "Owned agentic AI engagements influencing $50M in pipeline."}]})
    check("an inflated number fails",
          any(e["kind"] == "invented_number" for e in inflated["errors"]))
    unsourced = gates.check_integrity(profile, {"bullets": [{"text": "Built a data platform."}]})
    check("a bullet with no source fails", any(e["kind"] == "no_source" for e in unsourced["errors"]))
    fake = gates.check_integrity(profile, {"bullets": [{"source_id": "nope-9", "text": "Anything."}]})
    check("an unknown source fails", any(e["kind"] == "unknown_source" for e in fake["errors"]))
    drifted = gates.check_integrity(profile, {"bullets": [{
        "source_id": "northwind-1", "text": "Managed a global machine learning platform for a bank."}]})
    check("a rewrite that became a new claim fails",
          any(e["kind"] == "drifted_from_source" for e in drifted["errors"]))
    fake_title = gates.check_integrity(profile, {"bullets": [], "titles": [
        {"source_role": "Northwind Systems|Director of Product", "text": "Director of Product"}]})
    check("an upgraded title fails", any(e["kind"] == "unknown_role" for e in fake_title["errors"]))

    print("\npipeline")
    apps: list = []
    created = tracker.add_application(apps, {"company": "Northwind Systems", "role": "PM, AI Platform",
                                             "stage": "applied"}, today)
    check("an application is created", created["created"] is True)
    dupe = tracker.add_application(apps, {"company": "northwind systems", "role": "PM, AI Platform"}, today)
    check("a duplicate is refused", dupe["created"] is False)
    app_id = created["application"]["id"]
    check("follow-up date is computed", created["application"]["next_action_due"] == "2026-08-28")
    illegal = tracker.advance(apps, app_id, "offer", today)
    check("an illegal stage jump is refused", illegal["ok"] is False)
    legal = tracker.advance(apps, app_id, "screen", date(2026, 8, 25))
    check("a legal stage move works", legal["ok"] is True)
    unclosed = tracker.advance(apps, app_id, "closed", date(2026, 8, 26))
    check("closing without a reason is refused", unclosed["ok"] is False)
    closed = tracker.advance(apps, app_id, "closed", date(2026, 8, 26), close_reason="rejected")
    check("closing with a reason works", closed["ok"] is True)
    due = tracker.followups(apps, date(2026, 9, 10))
    check("closed applications stop nagging", due["count"] == 0)

    print("\ngates + stories")
    empty_ivg = gates.run_ivg({}, [], today)
    check("an empty profile blocks planning", empty_ivg["blocking"] is True)
    ok_ivg = gates.run_ivg(profile, [], today)
    check("a filled profile clears", ok_ivg["blocking"] is False)
    bank = stories.build_bank(profile)
    check("story frames start empty",
          all(not any(t["frame"].values()) for t in bank["themes"]))

    print(f"\n{len(PASSED)} passed, {len(FAILED)} failed")
    if FAILED:
        sys.exit(1)


if __name__ == "__main__":
    main()
