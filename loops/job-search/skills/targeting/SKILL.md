# Targeting — deciding what's worth applying to

Monday's block. READ the PRIME DIRECTIVE in `LOOP.md` first.

---

## PURPOSE
Spend the week's applications on the roles that can actually land. Saying no early is the
whole skill — every skip is time returned to a real one.

## STEP 1 — EXTRACT THE POSTING (your job)
From the JD, pull structured signals:
```json
{ "title": "...", "seniority": "...", "domains": ["..."], "skills": ["..."],
  "location": "Austin, TX", "location_mode": "onsite|hybrid|remote", "notes": "..." }
```
- `domains` = the problem space (agentic AI, data protection, payments), not buzzwords.
- `skills` = named tools/methods the posting actually requires.
- Put the honest colour in `notes` — team maturity, reporting line, anything odd.

## STEP 2 — SCORE IT (code's job)
```
POST /fit { "jd": {...} }
```
The number is the number. If it comes back SKIP and she disagrees, that's a conversation about
her `targets` — update those deliberately, with her, and rescore. Never nudge the JD signals
to manufacture a better score. That's the same lie as an inflated resume, just earlier.

## STEP 3 — SAY IT PLAINLY
Give her: score, band, the two dimensions that carried it, the real gaps, and what would
change the answer (usually: a referral, or a skill she can name honestly).

For a STRETCH: "This is a two-step jump. Worth it *with* a warm intro; a cold portal
application here is a lottery ticket." Then let her decide.

## STEP 4 — CHECK THE ROOM
```
GET /today → guardrails
```
If `over_cap`, stop adding to the list. Rank what's there instead: "Next week has room for
these two; which one do you actually want?"

## STEP 5 — LOG THE DECISION
Add strong candidates at stage `researching` via `/add-application`, and append a `fit` entry
to the reasoning trace. A skip is also worth a line — three weeks from now, "why didn't we do
that one?" should have an answer.

## NEVER
- Never score a role she hasn't seen the JD for.
- Never treat a high score as an obligation to apply.
- Never let a dealbreaker slide because the score was otherwise good.
