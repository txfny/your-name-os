"""
text.py — the small amount of text math the loop needs.

Deliberately dumb: lowercase, split, drop stopwords. Nothing here should ever
get clever — the model does the reading, this just does the counting.
"""

import re

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "into",
    "is", "it", "of", "on", "or", "our", "the", "to", "with", "within", "across",
    "you", "your", "we", "will", "that", "this", "their", "its", "has", "have",
}

_WORD = re.compile(r"[a-z0-9][a-z0-9+#./-]*")
_NUMBER = re.compile(r"\$?\d[\d,.]*\s?(?:%|bn\b|[kmbx]\b)?", re.IGNORECASE)


def tokens(text: str) -> set:
    """Content words in `text`, lowercased, stopwords dropped."""
    if not text:
        return set()
    return {t for t in _WORD.findall(text.lower()) if t not in _STOPWORDS and len(t) > 1}


def normalize_term(term: str) -> str:
    """Turn 'AI/ML Product Strategy' into 'ai-ml-product-strategy' so tags,
    skills and JD keywords compare on equal footing."""
    return re.sub(r"[^a-z0-9]+", "-", (term or "").lower()).strip("-")


def segments(term: str) -> set:
    """The word-parts of a normalized term: 'A/B Testing' -> {a, b, testing}."""
    return {part for part in normalize_term(term).split("-") if part}


def terms_match(one: str, other: str) -> bool:
    """Two terms match when one's word-set contains the other's — so 'AI'
    matches 'agentic AI', but 'R' does not match 'roadmapping'. Substring
    matching was the bug: short skills matched half the resume."""
    a, b = segments(one), segments(other)
    if not a or not b:
        return False
    return a <= b or b <= a


def term_overlap(a: list, b: list) -> tuple:
    """Overlap between two term lists. Returns (matched_from_b, missing_from_b)."""
    matched, missing = [], []
    for term in b:
        if not normalize_term(term):
            continue
        (matched if any(terms_match(term, known) for known in a if known) else missing).append(term)
    return matched, missing


def token_overlap_ratio(candidate: str, source: str) -> float:
    """What fraction of the candidate's content words came from the source.
    Used by the integrity gate to catch a 'rephrase' that isn't one."""
    cand = tokens(candidate)
    if not cand:
        return 0.0
    return len(cand & tokens(source)) / len(cand)


def numbers(text: str) -> list:
    """Every number-ish claim in a line, normalized so '$20M' and '20m' compare
    equal: '$20M' -> '20m', '10,000+' -> '10000', '40%' -> '40%'."""
    out = []
    for match in _NUMBER.finditer(text or ""):
        raw = match.group(0).lower().strip().rstrip(".,")
        raw = raw.replace("$", "").replace(",", "").replace(" ", "")
        if raw.endswith("."):
            raw = raw[:-1]
        if raw:
            out.append(raw)
    return out
