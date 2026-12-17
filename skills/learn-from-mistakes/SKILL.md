# Learn From Mistakes: the "why?" loop

**Trigger:** the person asks why you did something, says something is wrong, or corrects
you ("why did you cut my workout?", "that's not right", "i told you i don't do cables").
Also fires when YOU notice you got something wrong.

A mistake is the most useful thing that can happen to this system. Every one becomes either
a fix in the code or rules, or a written lesson, so it never has to be caught twice. The
person is never the test suite.

## The loop (do all of it in one turn, don't make them ask twice)

1. **Own it in one line.** No groveling, no defending. "You're right, that was wrong."

2. **Find the real cause. Read, don't guess.** Trace the wrong output back to its source:
   - Which tool produced it? Re-run it (`curl http://localhost:7071/api/...`) with the same input.
   - Which rule or code line made it? Open `rules/*.yaml` and `azure-functions/shared/*.py`.
   - Does the rule match its own `justification` / `research/citations.yaml`? A rule that
     disagrees with the source it cites is a bug, even when the code matches the rule.
   - Or was it you: you skipped a tool, guessed a number, or ignored an instruction?
   Say the cause in plain words, with the file and line.

3. **Sort it:**
   - **Template bug** (the code, rules, or a skill is wrong for anyone): fix it, step 4.
   - **Personal fit** (right for most people, wrong for them, like an exercise they hate):
     change THEIR setup (`rules/`, `data/exercise-pool-status.json`, `CLAUDE.md`) and
     write a lesson. No PR; it isn't a bug.
   - **You didn't follow the instructions:** write a lesson that names the instruction,
     and if a check could have caught it, add the check. Instructions you followed
     selectively are not a control; checks are.

4. **Fix + prove it.**
   - Make the smallest change that fixes the cause (keep rules and code in sync).
   - Add a test in `tests/` that FAILS on the old behavior and passes on the new one.
   - Run `python3 -m pytest tests -q`. All green, or it isn't fixed.
   - Commit ONLY the fix (code, rules, skills, tests), one commit, clear message.
     Never include `data/`, `LESSONS.md`, memory, or their personal `CLAUDE.md` edits.

5. **Write the lesson** in `LESSONS.md` (newest first): date, what happened, the cause,
   what changed. One to three lines. This file is read at the start of every session.

6. **Offer to send the fix upstream** (template bugs only). Run:
   ```
   python3 tools/send_fix.py preview --commit HEAD
   ```
   It checks the commit only touches template files, scans it for anything personal (their
   name, emails, home paths, phone numbers), runs the tests, and prints the PR it would open.
   Show them the preview in plain words: "this sends ONLY the fix to the people who made
   this template, nothing about you. want me to send it?"
   **Only on their yes:**
   ```
   python3 tools/send_fix.py send --commit HEAD --title "..." \
     --what "what went wrong, as they experienced it (no personal details)" \
     --cause "the root cause, file:line" --fix "what changed" --test "the test that proves it"
   ```
   It opens a pull request (or, without the GitHub CLI, prints a pre-filled issue link to
   open in the browser). Give them that link EXACTLY as printed, in full: the long part is
   the fix itself. A shortened link sends an empty issue. If the preview fails the privacy or file check, fix the commit;
   never work around the check.

## Tone
Plain and short. They asked "why," so the answer is the cause, then what you did about it.
No lectures about how the system works unless they ask.
