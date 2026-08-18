"""
fit.py — scoring a role against the profile.

Division of labor: the model READS the job description and extracts structured
signals (title, seniority, domains, skills, location). Code turns those signals
into a number using the weights in rules/fit-rubric.yaml. The model never gets
to decide the score — which is what stops a 2am "honestly this is basically a
perfect fit" from becoming an application.
"""

from .store import load_rules
from .text import normalize_term, term_overlap, tokens

_SENIORITY_ALIASES = {
    "intern": "intern", "associate": "analyst", "analyst": "analyst",
    "senior analyst": "senior_analyst", "sr analyst": "senior_analyst",
    "senior associate": "senior_analyst", "lead": "manager",
    "manager": "manager", "product manager": "manager",
    "senior manager": "senior_manager", "senior product manager": "senior_manager",
    "principal": "senior_manager", "group product manager": "director",
    "director": "director", "senior director": "director", "vp": "vp",
    "vice president": "vp", "head of product": "director",
}


def canonical_seniority(raw: str | None) -> str | None:
    if not raw:
        return None
    key = " ".join((raw or "").lower().replace("-", " ").replace("_", " ").split())
    if key in _SENIORITY_ALIASES:
        return _SENIORITY_ALIASES[key]
    # Longest alias first: "senior analyst" must win over "analyst".
    for alias in sorted(_SENIORITY_ALIASES, key=len, reverse=True):
        if alias in key:
            return _SENIORITY_ALIASES[alias]
    return None


def _phrase_present(phrase: str, blob: str) -> bool:
    """Most of the phrase's content words have to actually be there. One shared
    word ("manager") is a coincidence, not a match — and a false dealbreaker
    would kill a good role."""
    want = tokens(phrase)
    if not want:
        return False
    return len(want & tokens(blob)) / len(want) >= 0.6


def _profile_terms(profile: dict) -> dict:
    """Every term the profile can actually back with evidence."""
    tags, skills = [], list(profile.get("skills", []))
    titles = []
    for section in ("experience", "leadership"):
        for role in profile.get(section, []):
            titles.append(role.get("title", ""))
            for bullet in role.get("bullets", []):
                tags.extend(bullet.get("tags", []))
    return {"tags": tags, "skills": skills, "titles": titles}


def score_fit(profile: dict, jd: dict) -> dict:
    """`jd` is the model's structured read of a posting:
        { title, seniority, domains: [], skills: [], location, location_mode }
    Returns a score, the per-dimension breakdown, and — the useful part — what
    the profile cannot currently back.
    """
    rubric = load_rules("fit-rubric")
    weights = rubric["weights"]
    profile_terms = _profile_terms(profile)
    targets = profile.get("targets", {})
    breakdown = {}

    # --- title: does the profile's own history contain this kind of title ---
    jd_title = jd.get("title", "")
    title_pool = profile_terms["titles"] + list(targets.get("titles", []))
    title_tokens = set()
    for title in title_pool:
        title_tokens |= tokens(title)
    jd_title_tokens = tokens(jd_title)
    title_ratio = (len(jd_title_tokens & title_tokens) / len(jd_title_tokens)) if jd_title_tokens else 0.0
    breakdown["title_match"] = {
        "score": round(weights["title_match"] * title_ratio, 1),
        "max": weights["title_match"],
        "detail": f"{len(jd_title_tokens & title_tokens)}/{len(jd_title_tokens)} title words appear in past titles or stated targets",
    }

    # --- domain: where the evidence actually lives ---
    domains = jd.get("domains", [])
    matched_domains, missing_domains = term_overlap(
        profile_terms["tags"] + profile_terms["skills"] + profile_terms["titles"], domains
    )
    domain_ratio = (len(matched_domains) / len(domains)) if domains else 0.5
    breakdown["domain_overlap"] = {
        "score": round(weights["domain_overlap"] * domain_ratio, 1),
        "max": weights["domain_overlap"],
        "matched": matched_domains,
        "missing": missing_domains,
    }

    # --- skills: named tools/methods with a bullet behind them ---
    jd_skills = jd.get("skills", [])
    matched_skills, missing_skills = term_overlap(
        profile_terms["skills"] + profile_terms["tags"], jd_skills
    )
    skill_ratio = (len(matched_skills) / len(jd_skills)) if jd_skills else 0.5
    breakdown["skill_overlap"] = {
        "score": round(weights["skill_overlap"] * skill_ratio, 1),
        "max": weights["skill_overlap"],
        "matched": matched_skills,
        "missing": missing_skills,
    }

    # --- seniority: one step up is the target, not a risk ---
    ladder = rubric["seniority_ladder"]
    scoring = rubric["seniority_scoring"]
    current = canonical_seniority(profile.get("current_level"))
    target_level = canonical_seniority(jd.get("seniority") or jd.get("title"))
    if current in ladder and target_level in ladder:
        step = ladder.index(target_level) - ladder.index(current)
        if step == 0:
            sen_score, note = scoring["same_level"], "same level"
        elif step == 1:
            sen_score, note = scoring["one_step_up"], "one step up — this is the target"
        elif step == 2:
            sen_score, note = scoring["two_steps_up"], "two steps up — needs a referral to be real"
        elif step >= 3:
            sen_score, note = scoring["three_plus_up"], "three+ steps up — a lottery ticket, not a plan"
        elif step == -1:
            sen_score, note = scoring["one_step_down"], "a step down — fine, but name why"
        else:
            sen_score, note = scoring["two_plus_down"], "well below current level"
    else:
        sen_score = scoring["same_level"] * 0.6
        note = "seniority unclear — ask before scoring this one seriously"
    breakdown["seniority_fit"] = {"score": round(float(sen_score), 1), "max": weights["seniority_fit"], "detail": note}

    # --- location ---
    loc_scoring = rubric["location_scoring"]
    jd_location = normalize_term(jd.get("location", ""))
    mode = normalize_term(jd.get("location_mode", ""))
    preferred = [normalize_term(x) for x in targets.get("locations", [])]
    if mode == "remote" or (preferred and any(p and p in jd_location for p in preferred)):
        loc_score, loc_note = loc_scoring["preferred"], "in a preferred location (or remote)"
    elif not preferred:
        loc_score, loc_note = loc_scoring["acceptable"], "no stated location preference yet"
    else:
        loc_score, loc_note = loc_scoring["requires_relocation"], "would mean relocating"
    breakdown["location_fit"] = {"score": round(float(loc_score), 1), "max": weights["location_fit"], "detail": loc_note}

    # --- the friend's own non-negotiables ---
    must_haves = targets.get("must_haves", [])
    jd_blob = " ".join([jd.get("title", ""), jd.get("location", ""), " ".join(domains),
                        " ".join(jd_skills), jd.get("notes", "")])
    met = [m for m in must_haves if _phrase_present(m, jd_blob)]
    must_ratio = (len(met) / len(must_haves)) if must_haves else 1.0
    breakdown["must_haves"] = {
        "score": round(weights["must_haves"] * must_ratio, 1),
        "max": weights["must_haves"],
        "met": met,
        "unclear": [m for m in must_haves if m not in met],
    }

    total = round(sum(dim["score"] for dim in breakdown.values()), 1)

    # A dealbreaker caps the score no matter how pretty the rest looks.
    dealbreakers_hit = [d for d in targets.get("dealbreakers", []) if _phrase_present(d, jd_blob)]
    capped = False
    if dealbreakers_hit:
        cap = rubric["dealbreaker_score_cap"]
        if total > cap:
            total, capped = float(cap), True

    band = next(b for b in rubric["bands"] if total >= b["min"])
    return {
        "score": total,
        "band": band["key"],
        "band_label": band["label"],
        "breakdown": breakdown,
        "dealbreakers_hit": dealbreakers_hit,
        "score_capped_by_dealbreaker": capped,
        "gaps": {
            "domains": breakdown["domain_overlap"]["missing"],
            "skills": breakdown["skill_overlap"]["missing"],
        },
    }
