# Pipeline — follow-ups, stages, and the Friday read

Wednesday's outreach block and Friday's review. READ the PRIME DIRECTIVE in `LOOP.md` first.

---

## PURPOSE
Keep the pipeline truthful with almost no effort, so the search never depends on her
remembering anything on a bad day.

## FOLLOW-UPS (Wednesday)
```
GET /followups?date=YYYY-MM-DD
```
Work `overdue` first, then `due_today`. For each: draft the actual message — short, specific,
no apology for existing. Then:
```
POST /log-touch { "id": "...", "kind": "email|call|referral|thank_you|note", "note": "...", "date": "..." }
```
If a follow-up has gone 30+ days with no reply, `/ivg` will say so. Close it as `ghosted` and
move on — an honest pipeline is a shorter one.

## STAGE MOVES (whenever they happen)
```
POST /advance { "id": "...", "to_stage": "screen", "date": "...", "note": "..." }
```
Illegal jumps are refused on purpose — if the pipeline says `applied` and she's about to do a
final round, something was never logged. Fix the history, don't fight the gate.

Closing requires a reason: `rejected | ghosted | withdrew | role_pulled | accepted | declined_offer`.

## THE FRIDAY READ
```
GET /week-review?date=YYYY-MM-DD
```
Report: what moved, what's stale, conversion rates, and one thing that's working. Rules for
this conversation:
- Rates describe a resume and a market. Never a person. Say it that way.
- A week with zero applications and one hard conversation is a fine week.
- If `drift.drifted` is true, ask how she's doing before you ask about the pipeline. The
  answer is usually not about jobs.

## WHEN A REJECTION LANDS
Log it, then stop being a pipeline. Ask if she wants to talk about it or leave it. If there's
a pattern across several (all at screen stage, all in one domain), name the pattern once,
gently, when she's not in the middle of feeling it.

## NEVER
- Never edit `applications.json` by hand.
- Never let a "we should follow up" become a guilt list. Overdue means overdue, not failing.
- Never suggest reapplying to the same open req.
