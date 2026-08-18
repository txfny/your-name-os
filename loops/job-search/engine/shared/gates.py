"""
gates.py — the two validators.

IVG (input gate) runs BEFORE the loop plans anything: is the data complete
enough to reason from? OVG (output gate) runs BEFORE anything leaves the
laptop: does every claim trace back to something true?

The integrity check is the reason this loop exists in code instead of in a
chat window. A model that wants to be helpful will round a resume upward. This
one can't: a bullet without a real source id, or with a number its source
doesn't contain, is an ERROR and the loop refuses to ship it.
"""

from datetime import date

from .store import bullet_by_id, load_rules
from .text import numbers, token_overlap_ratio, tokens


# ---------- IVG: is the data good enough to reason from? ----------------------

def run_ivg(profile: dict, applications: list, target: date) -> dict:
    gaps = []

    if not profile:
        gaps.append({
            "kind": "profile_empty",
            "detail": "data/profile.json is empty. Import the master resume first "
                      "(tools/import_resume.py) — nothing downstream is trustworthy without it.",
            "blocking": True,
        })
    else:
        if not profile.get("targets", {}).get("titles"):
            gaps.append({"kind": "no_target_titles",
                         "detail": "No target titles set. Ask what they're actually aiming for — "
                                   "fit scores are noise until this exists.",
                         "blocking": False})
        for section in ("experience", "leadership"):
            for role in profile.get(section, []):
                for bullet in role.get("bullets", []):
                    if not bullet.get("id"):
                        gaps.append({"kind": "bullet_missing_id",
                                     "detail": f"A bullet under {role.get('org')} has no id — "
                                               "the integrity gate can't trace it.",
                                     "blocking": True})

    ghost_after = load_rules("pipeline").get("ghost_after_days", 30)
    for app in applications:
        if app.get("stage") == "closed":
            if not app.get("close_reason"):
                gaps.append({"kind": "closed_without_reason",
                             "detail": f"{app.get('company')} — {app.get('role')} is closed with no reason logged. "
                                       "The reason is the only thing a rejection is good for.",
                             "blocking": False})
            continue
        last = app.get("last_touch")
        if last:
            quiet = (target - date.fromisoformat(last)).days
            if quiet >= ghost_after:
                gaps.append({"kind": "should_be_ghosted",
                             "detail": f"{app.get('company')} — {app.get('role')}: {quiet} days of silence. "
                                       "Close it as ghosted so the pipeline tells the truth.",
                             "blocking": False,
                             "application_id": app.get("id")})

    blocking = [g for g in gaps if g["blocking"]]
    return {
        "status": "gaps_found" if gaps else "clear",
        "blocking": bool(blocking),
        "gaps": gaps,
        "summary": ("Data is clean — plan away." if not gaps
                    else f"{len(gaps)} gap(s), {len(blocking)} blocking."),
    }


# ---------- OVG: does every claim trace back to something true? --------------

def check_integrity(profile: dict, tailored: dict) -> dict:
    """`tailored` is what the model wants to ship:
        { "bullets": [ { "source_id": "...", "text": "rewritten line" }, ... ],
          "titles":  [ { "source_role": "org|title", "text": "..." } ] (optional) }
    """
    rules = load_rules("integrity")["rules"]
    flags_list = load_rules("integrity").get("inflation_flags", [])
    errors, warnings = [], []

    for i, bullet in enumerate(tailored.get("bullets", [])):
        label = f"bullet[{i}]"
        text = bullet.get("text", "")
        source_id = bullet.get("source_id")

        if rules.get("require_source_id") and not source_id:
            errors.append({"where": label, "kind": "no_source",
                           "detail": "No source_id. Every line on a resume has to come from somewhere.",
                           "text": text})
            continue

        source = bullet_by_id(profile, source_id)
        if not source:
            errors.append({"where": label, "kind": "unknown_source",
                           "detail": f"source_id '{source_id}' is not in profile.json.",
                           "text": text})
            continue

        if rules.get("numbers_must_exist_in_source"):
            source_numbers = set(numbers(source.get("text", "")))
            for metric in source.get("metrics", []):
                source_numbers |= set(numbers(metric))
            invented = [n for n in numbers(text) if n not in source_numbers]
            if invented:
                errors.append({"where": label, "kind": "invented_number",
                               "detail": f"{invented} appear in the rewrite but not in the source bullet.",
                               "source_id": source_id, "text": text})

        min_overlap = rules.get("min_token_overlap_with_source", 0.45)
        ratio = token_overlap_ratio(text, source.get("text", ""))
        if ratio < min_overlap:
            errors.append({"where": label, "kind": "drifted_from_source",
                           "detail": f"Only {round(ratio * 100)}% of this line's words come from its source "
                                     f"(floor is {round(min_overlap * 100)}%). That's a new claim, not a rephrase.",
                           "source_id": source_id, "text": text})

        hit = [flag for flag in flags_list if flag in text.lower()]
        if hit:
            warnings.append({"where": label, "kind": "inflation_language",
                             "detail": f"Reads as inflated: {hit}.", "text": text})

    if rules.get("lock_titles_and_dates"):
        known = set()
        for section in ("experience", "leadership"):
            for role in profile.get(section, []):
                known.add(f"{role.get('org')}|{role.get('title')}")
        for entry in tailored.get("titles", []):
            if entry.get("source_role") not in known:
                errors.append({"where": "titles", "kind": "unknown_role",
                               "detail": f"'{entry.get('source_role')}' isn't a role in profile.json. "
                                         "Titles and dates are copied, never adjusted.",
                               "text": entry.get("text")})

    return {
        "status": "fail" if errors else ("warn" if warnings else "pass"),
        "errors": errors,
        "warnings": warnings,
        "summary": ("Every line traces back to real evidence."
                    if not errors and not warnings else
                    f"{len(errors)} error(s), {len(warnings)} warning(s). "
                    "Fix errors before this goes anywhere."),
    }


def run_ovg(profile: dict, payload: dict) -> dict:
    """Full pre-send check: integrity, plus the boring things that lose interviews."""
    result = check_integrity(profile, payload)
    warnings = list(result["warnings"])

    bullets = payload.get("bullets", [])
    if len(bullets) > 18:
        warnings.append({"where": "resume", "kind": "too_long",
                         "detail": f"{len(bullets)} bullets. One page holds ~14–18; cut the weakest."})
    quantified = [b for b in bullets if numbers(b.get("text", ""))]
    if bullets and len(quantified) / len(bullets) < 0.4:
        warnings.append({"where": "resume", "kind": "thin_on_evidence",
                         "detail": "Under 40% of bullets carry a number. The profile has more metrics than this — use them."})
    if payload.get("cover_note"):
        note_tokens = tokens(payload["cover_note"])
        if len(note_tokens) > 200:
            warnings.append({"where": "cover_note", "kind": "too_long",
                             "detail": "Cover note is long enough that nobody finishes it. Three short paragraphs."})

    result["warnings"] = warnings
    if result["status"] == "pass" and warnings:
        result["status"] = "warn"
    return result
