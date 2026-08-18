# Intake — master resume → profile

Turns a .docx resume into `data/profile.json`, the evidence base everything else reads.
READ the PRIME DIRECTIVE in `LOOP.md` first.

---

## PURPOSE
Structure, then meaning. Code extracts roles, dates and bullets (with stable ids). You and
{{FRIEND_NAME}} supply what code can't know: what she's aiming for, what each bullet is
*evidence of*, and what she won't accept.

## STEP 1 — IMPORT
```
python3 loops/job-search/tools/import_resume.py /path/to/Master_Resume.docx
```
It writes a draft profile and prints what still needs a human. Never hand-write the profile
from a PDF you read — the ids have to come from the importer or the integrity gate can't
trace anything.

If the resume isn't a .docx: ask her to export one. Reading a PDF and retyping it is exactly
the moment fabrication sneaks in.

## STEP 2 — READ IT BACK TO HER
Show what came through: roles, dates, titles, how many bullets each. Ask about anything that
looks mangled (rotation programs and promotions are where parsers get confused). Fix in the
JSON, keep the ids stable.

## STEP 3 — TAG THE BULLETS  ← the part that makes fit scoring work
For each bullet ask: **what is this evidence of?** Tags are short, lowercase, hyphenated:
`agentic-ai`, `zero-to-one`, `cross-functional`, `pricing-model`, `ga-launch`.

Rules:
- Tag what the bullet *demonstrates*, not the words it contains.
- 3–6 tags. More than that and everything matches everything.
- Don't invent capability. "Ran a PoC with an ML team" is not `machine-learning`.

## STEP 4 — TARGETS, IN HER WORDS
Fill `targets`:
- `titles` — what she's actually going for (not what she'd settle for)
- `industries`, `locations` — real ones; "remote" counts
- `must_haves` — what makes a job worth leaving for
- `dealbreakers` — the ones that cap a score no matter how shiny the rest is

Also set `current_level` (`analyst | senior_analyst | manager | senior_manager | director`) —
the seniority math depends on it.

## STEP 5 — VERIFY
```
GET /ivg
```
Must come back non-blocking. Then tell her what the loop can now do, and stop. Intake day is
not application day.

## NEVER
- Never add a bullet she didn't write. If she describes new work out loud, *she* approves the
  wording, and it goes in the profile as a real bullet before it can be used anywhere.
- Never "improve" a bullet's numbers during intake.
- Never leave `data/profile.json` anywhere but her machine.
