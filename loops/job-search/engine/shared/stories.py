"""
stories.py — the interview story bank, scaffolded from evidence.

Code groups the profile's bullets into the themes interviews actually ask about
and hands back empty STAR frames with the source bullet attached. The model
writes the prose WITH the friend — a story they didn't say out loud isn't a
story they can tell under pressure.
"""

from .store import all_bullets
from .text import tokens

# The questions that show up in nearly every PM-ish loop, and the language that
# signals a bullet can answer them.
THEMES = {
    "ambiguity": ["concept", "zero", "from scratch", "founded", "launched", "new", "emerging", "designed"],
    "influence_without_authority": ["cross functional", "cross-functional", "alignment", "stakeholder",
                                    "partner", "coordinating", "led", "leading", "secured"],
    "scale_and_operations": ["scaled", "repeatable", "process", "operating", "automated", "orchestration", "enabling"],
    "data_and_judgment": ["model", "analysis", "analyzed", "benchmark", "pricing", "roi", "sizing", "quantify"],
    "customer_facing": ["customer", "enterprise", "fortune", "engagement", "poc", "buyer", "partner"],
    "conflict_or_failure": ["cut", "reduced", "manual", "delayed", "risk", "tradeoff", "pivot"],
    "leadership_and_values": ["diversity", "inclusion", "community", "mentor", "board", "nonprofit", "founded"],
}


def build_bank(profile: dict) -> dict:
    bullets = all_bullets(profile)
    bank, uncovered = [], []

    for theme, signals in THEMES.items():
        signal_tokens = set()
        for signal in signals:
            signal_tokens |= tokens(signal)
        candidates = []
        for bullet in bullets:
            hits = tokens(bullet.get("text", "")) & signal_tokens
            if hits:
                candidates.append({
                    "source_id": bullet.get("id"),
                    "org": bullet.get("org"),
                    "title": bullet.get("title"),
                    "text": bullet.get("text"),
                    "signal_strength": len(hits),
                })
        candidates.sort(key=lambda c: c["signal_strength"], reverse=True)
        if candidates:
            bank.append({
                "theme": theme,
                "candidates": candidates[:3],
                "frame": {"situation": "", "task": "", "action": "", "result": "", "what_you_learned": ""},
                "status": "unwritten",
            })
        else:
            uncovered.append(theme)

    return {
        "themes": bank,
        "uncovered_themes": uncovered,
        "note": ("Frames are empty on purpose. Fill them in her words, out loud, one at a time — "
                 "a story written for her is a story she'll blank on."),
    }


def merge_written(bank: dict, written: list) -> dict:
    """Fold already-written stories (data/stories.json) into a freshly built bank
    so rebuilding never overwrites work she actually did."""
    by_theme = {story.get("theme"): story for story in written}
    for entry in bank["themes"]:
        existing = by_theme.get(entry["theme"])
        if existing and any((existing.get("frame") or {}).values()):
            entry["frame"] = existing["frame"]
            entry["status"] = existing.get("status", "written")
            entry["source_id"] = existing.get("source_id")
    return bank
