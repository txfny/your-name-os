#!/usr/bin/env python3
"""
import_resume.py — master resume (.docx) -> data/profile.json

Reads a Word resume with the standard library only (a .docx is a zip of XML)
and writes a DRAFT profile: roles, dates, bullets, and a stable id per bullet.
Those ids are what make the rest of the loop honest — every tailored line has to
point back at one.

What this does NOT do: decide what anything means. Tags, target titles, current
level and dealbreakers are left empty on purpose for Claude to fill in with the
person, in their words. Structure is code's job; meaning is theirs.

Usage:
    python3 tools/import_resume.py ~/Desktop/Master_Resume.docx
    python3 tools/import_resume.py resume.docx --out /tmp/profile.json --print
"""

import argparse
import html
import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine"))
from shared.text import normalize_term, numbers  # noqa: E402

DATA_PROFILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "profile.json"
)

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_PHONE = re.compile(r"\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}")
_LINKEDIN = re.compile(r"linkedin\.com/\S+", re.IGNORECASE)
_MONTHS = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
_DATE_RANGE = re.compile(
    rf"({_MONTHS}\s+\d{{4}})\s*[-–—to]+\s*({_MONTHS}\s+\d{{4}}|Present|Current)",
    re.IGNORECASE,
)
# Order matters: "LEADERSHIP EXPERIENCE AND COMMUNITY OUTREACH" is leadership,
# even though the word "experience" is sitting right there in it.
_SECTIONS = {
    "leadership": ["leadership", "community", "volunteer", "activities"],
    "education": ["education", "academic"],
    "skills": ["skills", "certifications", "technical"],
    "experience": ["professional experience", "work experience", "experience"],
}


def paragraphs(path: str) -> list:
    """Every paragraph in reading order: (text, is_list_item)."""
    with zipfile.ZipFile(path) as archive:
        xml = archive.read("word/document.xml").decode("utf-8", "replace")

    out = []
    for block in re.findall(r"<w:p[ >].*?</w:p>|<w:p/>", xml, flags=re.S):
        is_list = "<w:numPr>" in block
        text = re.sub(r"<w:tab[^>]*/>", " ", block)
        text = re.sub(r"<[^>]+>", "", text)
        text = html.unescape(text).replace("\xa0", " ").strip()
        text = re.sub(r"\s{2,}", "  ", text)
        if not text or len(text) < 3:
            continue
        out.append((text, is_list))
    return out


def _strip_shape_noise(text: str) -> str:
    """Text boxes carry a shape id glued to the front of their first line
    ('right12509500PROFESSIONAL EXPERIENCE', '00  name@example.com'). Strip only
    those shapes — a line that is genuinely a phone number stays intact."""
    text = re.sub(r"^(?:right|center|left)[-\d]*\s*", "", text)
    text = re.sub(r"^[-\d]{4,}(?=[A-Za-z])", "", text)
    text = re.sub(r"^0{2,}\s+", "", text)
    return text.strip()


_CITY_STATE = re.compile(r"([A-Z][A-Za-z.\- ]+,\s*[A-Z]{2})\b")


def _has_contact(line: str) -> bool:
    return bool(_EMAIL.search(line) or _PHONE.search(line) or _LINKEDIN.search(line))


def _section_for(line: str) -> str | None:
    lowered = re.sub(r"[^a-z& ]", "", line.lower()).strip()
    if len(lowered) > 60:
        return None
    letters = [c for c in line if c.isalpha()]
    if not letters or sum(c.isupper() for c in letters) / len(letters) < 0.7:
        return None
    for section, names in _SECTIONS.items():
        if any(name in lowered for name in names):
            return section
    return None


def parse(path: str) -> dict:
    profile = {
        "name": "",
        "contact": {"email": "", "phone": "", "location": "", "linkedin": ""},
        "current_level": "",          # Claude fills: analyst | senior_analyst | manager | ...
        "headline": "",
        "experience": [],
        "leadership": [],
        "education": [],
        "skills": [],
        "certifications": [],
        "publications": [],
        "targets": {"titles": [], "industries": [], "locations": [],
                    "must_haves": [], "dealbreakers": []},
        "source": {"file": os.path.basename(path), "imported_by": "tools/import_resume.py"},
    }

    section, current_role, counters = None, None, {}
    seen = set()
    for raw, is_list in paragraphs(path):
        line = _strip_shape_noise(raw)
        if not line:
            continue
        # Word repeats text-box contents in the XML; keep the first copy only.
        if (line, is_list) in seen:
            continue
        seen.add((line, is_list))

        if _has_contact(line):
            for pattern, key in ((_EMAIL, "email"), (_PHONE, "phone"), (_LINKEDIN, "linkedin")):
                match = pattern.search(line)
                if match and not profile["contact"][key]:
                    profile["contact"][key] = match.group(0)
            continue

        found = _section_for(line)
        if found:
            section, current_role = found, None
            continue

        if section is None:
            # Above the first section header: the name, then contact scraps.
            city_state = _CITY_STATE.search(line)
            if city_state and not profile["contact"]["location"]:
                # City and state only — a home street address has no business in
                # a file the loop reads every day.
                profile["contact"]["location"] = city_state.group(1).strip()
            elif not profile["name"] and 2 <= len(line.split()) <= 5 and "," not in line:
                profile["name"] = line
            continue

        if section == "skills":
            for label, key in (("skills:", "skills"), ("certifications:", "certifications"),
                               ("publications:", "publications")):
                if line.lower().startswith(label):
                    value = line.split(":", 1)[1]
                    items = [p.strip(" .") for p in re.split(r",(?![^“”\"]*[”\"])", value) if p.strip(" .")]
                    profile[key].extend(items)
                    break
            continue

        if section == "education":
            profile["education"].append({"line": line})
            continue

        if section in ("experience", "leadership"):
            match = _DATE_RANGE.search(line)
            if match:
                org = line[: match.start()].strip(" -–—\t")
                org = re.sub(r"\s{2,}", " ", org).strip(" -–—,")
                slug = normalize_term(org)[:28] or f"role{len(profile[section]) + 1}"
                # Same employer, several stints — keep ids unique so bullets
                # always point at exactly one role.
                if any(r["id"].split("--")[0] == slug for s_ in ("experience", "leadership") for r in profile[s_]):
                    slug = f"{slug}--{sum(1 for s_ in ('experience', 'leadership') for r in profile[s_] if r['id'].split('--')[0] == slug) + 1}"
                counters.setdefault(slug, 0)
                current_role = {
                    "id": slug,
                    "org": org,
                    "title": "",
                    "location": "",
                    "start": match.group(1),
                    "end": match.group(2),
                    "bullets": [],
                }
                profile[section].append(current_role)
                continue
            if current_role is None:
                continue
            if is_list or line.endswith("."):
                counters[current_role["id"]] = counters.get(current_role["id"], 0) + 1
                current_role["bullets"].append({
                    "id": f"{current_role['id']}-{counters[current_role['id']]}",
                    "text": line,
                    "tags": [],                 # Claude fills these with her
                    "metrics": numbers(line),
                })
            elif not current_role["title"]:
                current_role["title"] = line
            else:
                # A second title under the same dated header (rotation programs,
                # promotions) — same org and dates, its own bullets.
                sibling_id = f"{current_role['id']}-b{len([r for r in profile[section] if r['org'] == current_role['org']])}"
                current_role = {
                    "id": sibling_id,
                    "org": current_role["org"],
                    "title": line,
                    "location": current_role.get("location", ""),
                    "start": current_role["start"],
                    "end": current_role["end"],
                    "bullets": [],
                }
                profile[section].append(current_role)
    return profile


def todos(profile: dict) -> list:
    """What a human still has to answer. Printed so nobody mistakes a draft for
    a finished profile."""
    items = []
    if not profile["name"]:
        items.append("name — couldn't read it off the header, ask her")
    if not profile["current_level"]:
        items.append("current_level — analyst | senior_analyst | manager | senior_manager | director")
    if not profile["targets"]["titles"]:
        items.append("targets.titles — what she's actually aiming for, in her words")
    if not profile["targets"]["locations"]:
        items.append("targets.locations — where she'd genuinely live")
    if not profile["targets"]["must_haves"]:
        items.append("targets.must_haves / dealbreakers — the non-negotiables")
    untagged = sum(
        1 for section in ("experience", "leadership")
        for role in profile[section] for bullet in role["bullets"] if not bullet["tags"]
    )
    if untagged:
        items.append(f"tags on {untagged} bullets — what each one is EVIDENCE OF (fit scoring reads these)")
    return items


def main() -> None:
    parser = argparse.ArgumentParser(description="Import a .docx master resume into profile.json")
    parser.add_argument("resume", help="path to the .docx resume")
    parser.add_argument("--out", default=DATA_PROFILE, help="where to write (default: loop data/profile.json)")
    parser.add_argument("--print", action="store_true", dest="show", help="print the JSON too")
    args = parser.parse_args()

    profile = parse(args.resume)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(profile, f, indent=2, ensure_ascii=False)
        f.write("\n")

    roles = len(profile["experience"]) + len(profile["leadership"])
    bullets = sum(len(r["bullets"]) for s in ("experience", "leadership") for r in profile[s])
    print(f"✅ wrote {args.out}")
    print(f"   {roles} roles, {bullets} bullets, {len(profile['skills'])} skills")
    print("\n🟡 still needs a human:")
    for item in todos(profile):
        print(f"   • {item}")
    if args.show:
        print(json.dumps(profile, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
