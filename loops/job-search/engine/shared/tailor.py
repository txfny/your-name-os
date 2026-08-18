"""
tailor.py — choosing which existing evidence to lead with.

Tailoring a resume is a SELECTION problem, not a writing problem. This ranks the
bullets already in profile.json against a posting and hands the model an
evidence set with source ids attached. The model may rephrase for the posting's
language; it may not add anything that isn't here. gates.check_integrity()
enforces that afterwards.
"""

from .store import all_bullets
from .text import normalize_term, terms_match, tokens


_MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def _recency_key(end: str | None) -> tuple:
    """Sortable (year, month) from 'October 2025'. Anything still running sorts
    to the top — a resume leads with what you're doing now."""
    text = (end or "").strip().lower()
    if text in ("present", "current", ""):
        return (9999, 12)
    parts = text.replace(",", " ").split()
    year = next((int(p) for p in parts if p.isdigit() and len(p) == 4), 0)
    month = next((_MONTHS.index(p[:3]) + 1 for p in parts if p[:3] in _MONTHS), 1)
    return (year, month)


def _bullet_terms(bullet: dict) -> set:
    terms = tokens(bullet.get("text", ""))
    for tag in bullet.get("tags", []):
        terms |= set(normalize_term(tag).split("-"))
    return terms


def rank_bullets(profile: dict, jd: dict, per_role: int = 3) -> dict:
    """Rank every profile bullet against the posting.

    Returns the ranked evidence grouped by role (most recent role first, which
    is how a resume reads), plus the requirements nothing in the profile covers.
    """
    jd_terms = set()
    for field in ("title", "notes"):
        jd_terms |= tokens(jd.get(field, ""))
    for term in list(jd.get("domains", [])) + list(jd.get("skills", [])):
        jd_terms |= set(normalize_term(term).split("-"))
    jd_terms -= {""}

    scored = []
    for bullet in all_bullets(profile):
        overlap = _bullet_terms(bullet) & jd_terms
        # Quantified bullets earn a small edge: they're what survives a skim.
        metric_bonus = 0.5 if bullet.get("metrics") else 0.0
        scored.append({
            "id": bullet.get("id"),
            "org": bullet.get("org"),
            "title": bullet.get("title"),
            "section": bullet.get("section"),
            "end": bullet.get("end"),
            "text": bullet.get("text"),
            "tags": bullet.get("tags", []),
            "metrics": bullet.get("metrics", []),
            "match_score": round(len(overlap) + metric_bonus, 2),
            "matched_terms": sorted(overlap),
        })

    by_role: dict = {}
    for bullet in scored:
        key = f"{bullet['org']} — {bullet['title']}"
        by_role.setdefault(key, []).append(bullet)

    roles = []
    for key, bullets in by_role.items():
        bullets.sort(key=lambda b: b["match_score"], reverse=True)
        roles.append({
            "role": key,
            "section": bullets[0]["section"],
            "end": bullets[0]["end"],
            "lead_with": [b for b in bullets[:per_role]],
            "held_back": [b for b in bullets[per_role:]],
        })
    roles.sort(key=lambda r: _recency_key(r["end"]), reverse=True)  # current first, then most recent

    covered = set()
    for bullet in scored:
        if bullet["match_score"] >= 1:
            covered |= set(bullet["matched_terms"])

    requirements = list(jd.get("domains", [])) + list(jd.get("skills", []))
    listed_skills = list(profile.get("skills", []))
    uncovered, listed_only = [], []
    for req in requirements:
        if set(normalize_term(req).split("-")) & covered:
            continue
        # On the skills line but nothing in the history demonstrates it — worth
        # knowing before an interviewer finds it first.
        if any(terms_match(req, skill) for skill in listed_skills):
            listed_only.append(req)
        else:
            uncovered.append(req)

    return {
        "roles": roles,
        "top_evidence": sorted(scored, key=lambda b: b["match_score"], reverse=True)[:8],
        "uncovered_requirements": uncovered,
        "listed_but_undemonstrated": listed_only,
        "honesty_note": (
            "Nothing in the profile backs these yet. That's allowed — name the gap "
            "in the cover note or decide the role isn't worth the stretch. Do not "
            "write a bullet to cover it."
            if uncovered else
            "Every stated requirement has real evidence behind it."
        ),
    }
