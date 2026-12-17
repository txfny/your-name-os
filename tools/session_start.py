#!/usr/bin/env python3
"""Runs at the start of every session (Claude Code SessionStart hook, see
.claude/settings.json). Prints what the coach must know before its first word,
so it doesn't depend on the coach remembering to read it.

  1. LESSONS.md: mistakes that already happened once.
  2. If this copy hasn't been made theirs yet, the first-conversation welcome.

Other tools (Cline, etc.): run `python3 tools/session_start.py` yourself at the
start of a session; AGENTS.md says so."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(rel):
    p = os.path.join(ROOT, rel)
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""


def lessons_block():
    lines = [l for l in read("LESSONS.md").splitlines() if l.startswith("- ")]
    if not lines:
        return "LESSONS.md: none yet."
    return "LESSONS.md (don't repeat these):\n" + "\n".join(lines[:20])


def is_first_conversation():
    text = read("AGENTS.md") + "\n" + read("CLAUDE.md")
    unfilled = bool(re.search(r"^## Who is .*FILL THIS IN", text, re.M))
    sessions = os.path.join(ROOT, "data", "sessions")
    no_logs = not (os.path.isdir(sessions) and any(f.endswith(".json") for f in os.listdir(sessions)))
    return unfilled and no_logs


WELCOME = """FIRST CONVERSATION. This copy hasn't been made theirs yet.
Whatever they open with (even just "hi"), lead with a short, warm welcome, BEFORE any
training talk:
  - it starts empty on purpose, and ALL of it bends to them: the rooms, the look,
    the modules, the weekly plan, how you talk, even dropping the fitness part
  - you can build them rooms for anything they're into
  - ask what they want this to be for
Then follow "## Make it yours" in AGENTS.md and fill in "## Who is" there as they share."""


def main():
    out = [lessons_block()]
    if is_first_conversation():
        out.append(WELCOME)
    print("\n\n".join(out))


if __name__ == "__main__":
    main()
