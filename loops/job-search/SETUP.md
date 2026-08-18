# Setup — the job-search loop 🧭

Runs **entirely on your own computer**. No accounts, no keys, nothing to pay for.
Claude does almost all of this for you — this page is just so nothing is a mystery.

## One-time (≈10 min)
1. **Install Claude Code** and sign in:
   ```
   npm install -g @anthropic-ai/claude-code
   ```
   (No `npm`? Install Node first: https://nodejs.org)
2. Make sure you have **Python 3** (`python3 --version`; if not: https://www.python.org/downloads/).
3. Put your master resume somewhere you can find it, as a **.docx**.

## Day one
Open a terminal in this folder, run `claude`, and say:

> "Set up my job-search loop. My master resume is at ~/Desktop/Master_Resume.docx."

Claude will import it, read the roles back to you, ask what each bullet is evidence of, and
ask what you're actually aiming for. That's intake — about 20 minutes, once.

## Every day after
Just open `claude` and say what's going on: "found a role I like," "recruiter emailed,"
"got rejected," "I don't want to do this today." The loop figures out what today is.

Open `room/index.html` (double-click) any time you want to see where things stand.

## What's running under the hood (you can ignore this)
- A tiny local server (`engine/loop_server.py`) does the exact parts: what today is, what a
  role scores, what's overdue, and whether a tailored resume is honest.
- Your data is plain JSON in `data/` — profile, applications, stories. It never leaves your
  laptop and is never committed to git.
- No database, no cloud, no login.

If it ever feels stuck, you can start the engine yourself:
```
bash engine/start-loop.sh
```
…but normally Claude handles it. ♡

## The two things it will not do
It won't put anything on your resume that isn't already true — the check is code, so it
can't be talked into it. And it won't let the search turn into a grind: the weekly cap is
real, and the off days are actually off.
