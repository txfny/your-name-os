# Tailoring — writing the resume without lying

Tuesday's block. READ the PRIME DIRECTIVE in `LOOP.md` first.

---

## PURPOSE
Produce a version of her resume that speaks the posting's language using only evidence that
already exists. Selection and rephrasing. Nothing else.

## STEP 1 — GET THE EVIDENCE
```
POST /tailor { "jd": {...}, "per_role": 3 }
```
Returns, per role (current first): `lead_with`, `held_back`, matched terms, plus
`uncovered_requirements` (nothing backs these) and `listed_but_undemonstrated` (on her skills
line, no bullet proves it).

## STEP 2 — WRITE THE LINES
For each selected bullet, rewrite for this posting:
- Keep the source's numbers exactly. Don't add any.
- Lead with the outcome the posting cares about.
- Use the posting's vocabulary only where it's genuinely the same thing.
- Keep her voice. A resume that doesn't sound like her fails the interview it wins.

Each line carries the `source_id` it came from. That's not bookkeeping — it's the contract.

## STEP 3 — RUN THE GATE
```
POST /ovg { "bullets": [{ "source_id": "...", "text": "..." }], "titles": [...], "cover_note": "..." }
```
- `fail` → fix and rerun. Never send on a fail, never "explain away" an error.
- `invented_number` → you added something. Take it out.
- `drifted_from_source` → you wrote a new claim. Go back to what's true.
- warnings are judgment calls; read them out and let her decide.

## STEP 4 — THE GAPS, OUT LOUD
Tell her exactly what the posting asks for that she can't back. Then the honest options:
name it in the cover note, get a referral who can vouch for the adjacent thing, or skip.
Never a fourth option.

## STEP 5 — SEND, THEN LOG
She sends it. Then `/add-application` with `stage: "applied"`, the fit score, and the source
(referral, portal, recruiter). If `guardrails.over_cap` is true, it waits for next week.

## NEVER
- Never write a bullet for a skill she doesn't have "to get past the filter."
- Never change a title, an employer, or a date. Ever.
- Never pad to fill a page. Fewer, sharper, true.
