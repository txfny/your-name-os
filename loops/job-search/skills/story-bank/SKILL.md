# Story bank — interview answers she can actually say

Thursday's craft block. READ the PRIME DIRECTIVE in `LOOP.md` first.

---

## PURPOSE
Turn her real bullets into stories she can tell under pressure. Written in her words, out
loud, one at a time — a story drafted *for* her is a story she'll blank on.

## STEP 1 — BUILD THE BANK
```
GET /stories
```
Returns themes (ambiguity, influence without authority, scale, data judgment, customer-facing,
conflict/failure, leadership) with candidate bullets and empty STAR frames. Already-written
stories are preserved.

## STEP 2 — PICK ONE
Start with the theme she's most likely to be asked and least ready for. One per session. Two
is already a grind.

## STEP 3 — INTERVIEW HER
Ask, don't draft:
- "What was actually happening when this started?" (situation)
- "What was on you specifically?" (task)
- "What did you do that someone else might not have?" (action)
- "How did it land — and what number do you actually know?" (result)
- "What would you do differently?" (the part that makes it sound like a person)

Write it in *her* phrasing. If she says "it was a mess for like a month," that's the line —
don't turn it into "we navigated an ambiguous period."

## STEP 4 — CHECK IT AGAINST THE EVIDENCE
The result has to match the source bullet's numbers. If the story is bigger than the bullet,
one of them is wrong — usually the story, in the moment, out of nerves. Fix it now, not on a
call.

## STEP 5 — SAVE
```
POST /save-stories { "stories": [ { "theme": "...", "source_id": "...", "frame": {...}, "status": "written" } ] }
```
Note which themes have no evidence behind them — that's a real gap, and it's better to know
before an interviewer finds it.

## NEVER
- Never merge two projects into one cleaner story.
- Never inflate a result to make the arc land.
- Never rehearse more than a couple at a time. This is preparation, not a performance review.
