#!/usr/bin/env python3
"""send_fix.py: send ONE fix commit back to the template, safely.

    python3 tools/send_fix.py preview --commit HEAD
    python3 tools/send_fix.py send --commit HEAD --title "..." --what "..." --cause "..." --fix "..." --test "..."

What it guarantees, in code (not in a prompt):
  1. Only the fix travels. The commit is replayed onto a fresh copy of the upstream template
     in a temporary worktree, so your rename, your AGENTS.md edits, and your data never come along.
  2. Only template files. data/, memory, LESSONS.md, CLAUDE.md, AGENTS.md and the generated
     room files are refused.
  3. Nothing personal. The exact diff upstream would see is scanned for your name (read from
     your own setup), your git name/email, any email address, home-folder paths, and phone
     numbers. Any hit blocks the send.
  4. Tests pass on the upstream copy with the fix applied.
  5. Without the GitHub CLI, it prints a pre-filled issue link instead of failing.

Set YNO_UPSTREAM=owner/repo to point it somewhere else (used for practice runs).
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse

UPSTREAM = os.environ.get("YNO_UPSTREAM", "txfny/your-name-os")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ALLOWED_PREFIXES = ("azure-functions/", "rules/", "skills/", "tools/", "tests/", "schemas/",
                    "research/", "docs/", "modules/", "my_room/")
ALLOWED_FILES = ("README.md", "SETUP.md")
BLOCKED = ("data/", "memory-seed/", "LESSONS.md", "CLAUDE.md", "AGENTS.md",
           "my_room/room-data.js", "my_room/longview/longview-data.js",
           "my_room/longview/knowing.json", "my_room/someday.json", "my_room/spotify-playlists.json")

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
HOME = re.compile(r"/(Users|home)/(?!\{\{)[A-Za-z0-9._-]+")
PHONE = re.compile(r"(?<!\d)(\+?1[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?!\d)")
# Built from pieces so renaming the template ("{{YOUR_NAME}}" -> your name) can't rewrite it.
MARKER = "{" + "{YOUR_NAME}" + "}"
NOT_NAMES = {"", MARKER.lower(), "your_name", "you", "me"}
# The sent commit carries this identity, never yours (git author lines are public).
NEUTRAL = ("-c", "user.name=your-name-os user", "-c", "user.email=user@your-name-os.invalid")


def sh(*cmd, cwd=ROOT, check=True):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)}\n{r.stderr.strip()}")
    return r.stdout.strip()


# ---------- pure checks (unit-tested) ----------

def file_problems(paths):
    bad = []
    for p in paths:
        if any(p == b or p.startswith(b) for b in BLOCKED):
            bad.append(f"{p}: personal or generated file, never sent")
        elif not (p in ALLOWED_FILES or p.startswith(ALLOWED_PREFIXES)):
            bad.append(f"{p}: not a template file")
    return bad


def privacy_problems(patch, private_terms):
    """Scan only ADDED lines of a unified diff."""
    hits = []
    terms = [t for t in {t.strip() for t in private_terms} if t.lower() not in NOT_NAMES and len(t) >= 2]
    for line in patch.splitlines():
        if not line.startswith("+") or line.startswith("+++"):
            continue
        body = line[1:]
        for rx, label in ((EMAIL, "email"), (HOME, "home-folder path"), (PHONE, "phone number")):
            m = rx.search(body)
            if m:
                hits.append(f"{label}: {m.group()}")
        for t in terms:
            if re.search(rf"(?<!\w){re.escape(t)}(?!\w)", body, re.I):
                hits.append(f"personal term: {t}")
    return sorted(set(hits))


def names_from_setup(local_text, template_marker=MARKER):
    """Your name, read from what replaced {{YOUR_NAME}} in your copy."""
    names = set()
    for line in local_text.splitlines()[:5]:
        m = re.search(r"for (.+?)\s*(?:🌿|$)", line)
        if m and template_marker not in m.group(1):
            names.add(m.group(1).strip())
    return names


def names_from_claude_md(text):
    m = re.search(r"^## Who is (.+?)(?:\s+←.*)?$", text, re.M)
    return {m.group(1).strip()} if m and "{" + "{" not in m.group(1) else set()


def pr_body(what, cause, fix, test):
    return (f"**What went wrong**\n{what}\n\n**Root cause**\n{cause}\n\n**Fix**\n{fix}\n\n"
            f"**Proof**\n{test}\n\nTests pass on a clean copy of the template with this fix applied.\n\n"
            f"_Sent from a your-name-os copy via the \"why?\" loop (`skills/learn-from-mistakes`). "
            f"Checked by `tools/send_fix.py`: template files only, scanned for personal details._")


def issue_url(title, body, patch):
    full = body + "\n\n<details><summary>patch</summary>\n\n```diff\n" + patch[:5000] + "\n```\n</details>"
    q = urllib.parse.urlencode({"title": title, "body": full})
    return f"https://github.com/{UPSTREAM}/issues/new?{q}"


# ---------- git plumbing ----------

def private_terms(extra):
    terms = set(extra or [])
    for f, fn in (("SETUP.md", names_from_setup), ("AGENTS.md", names_from_claude_md), ("CLAUDE.md", names_from_claude_md)):
        p = os.path.join(ROOT, f)
        if os.path.exists(p):
            terms |= fn(open(p, encoding="utf-8").read())
    for key in ("user.name", "user.email"):
        v = sh("git", "config", key, check=False)
        if v:
            terms.add(v)
            terms |= {part for part in v.split() if len(part) >= 3}
    return terms


def build_on_upstream(commit, base=None, root=ROOT):
    """Replay the commit on a fresh upstream copy, as a neutral author.
    Returns (worktree_dir, patch, files)."""
    sha = sh("git", "rev-parse", commit, cwd=root)
    if base is None:
        sh("git", "fetch", "--quiet", f"https://github.com/{UPSTREAM}.git", "main", cwd=root)
        base = "FETCH_HEAD"
    base = sh("git", "rev-parse", base, cwd=root)
    wt = tempfile.mkdtemp(prefix="send-fix-")
    shutil.rmtree(wt)
    sh("git", "worktree", "add", "--quiet", "--detach", wt, base, cwd=root)
    r = subprocess.run(["git", *NEUTRAL, "cherry-pick", sha], cwd=wt, capture_output=True, text=True)
    if r.returncode != 0:
        subprocess.run(["git", "cherry-pick", "--abort"], cwd=wt, capture_output=True)
        cleanup(wt, root)
        raise RuntimeError("the fix doesn't apply cleanly to the current template "
                           "(it may depend on your personal edits). Send it as an issue instead.")
    sh("git", *NEUTRAL, "commit", "--amend", "--no-edit", "--reset-author", "--quiet", cwd=wt)
    patch = sh("git", "diff", base, "HEAD", cwd=wt)
    files = sh("git", "diff", "--name-only", base, "HEAD", cwd=wt).splitlines()
    return wt, patch, files


def cleanup(wt, root=ROOT):
    subprocess.run(["git", "worktree", "remove", "--force", wt], cwd=root, capture_output=True)


def run_tests(wt):
    r = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q"], cwd=wt, capture_output=True, text=True)
    last = (r.stdout.strip().splitlines() or ["(no output)"])[-1]
    return r.returncode == 0, last


def check(commit, extra_terms):
    wt, patch, files = build_on_upstream(commit)
    problems = file_problems(files) + privacy_problems(patch, private_terms(extra_terms))
    ok_tests, summary = run_tests(wt)
    if not ok_tests:
        problems.append(f"tests fail on the template with this fix: {summary}")
    return wt, patch, files, problems, summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["preview", "send"])
    ap.add_argument("--commit", default="HEAD")
    ap.add_argument("--title", default="Fix from the why? loop")
    for k in ("what", "cause", "fix", "test"):
        ap.add_argument(f"--{k}", default="(not given)")
    ap.add_argument("--private-term", action="append", help="anything else personal to block")
    a = ap.parse_args()

    try:
        wt, patch, files, problems, summary = check(a.commit, a.private_term)
    except RuntimeError as e:
        print(f"BLOCKED: {e}")
        return 1
    try:
        print(f"upstream: {UPSTREAM}\nfiles: {', '.join(files) or '(none)'}\ntests: {summary}")
        if problems:
            print("BLOCKED, nothing sent:\n  - " + "\n  - ".join(problems))
            return 1
        body = pr_body(a.what, a.cause, a.fix, a.test)
        if a.mode == "preview":
            print("privacy + file checks: clean\n\n--- pull request preview ---\n" + a.title + "\n\n" + body)
            print("\n--- diff ---\n" + patch)
            return 0

        # Ask GitHub who's logged in. (`gh auth status` fails if ANY saved account is stale.)
        if not shutil.which("gh") or subprocess.run(["gh", "api", "user"], capture_output=True).returncode != 0:
            print("No GitHub CLI login here, so open this link to send it as an issue:\n" + issue_url(a.title, body, patch))
            return 0
        branch = "fix/" + re.sub(r"[^a-z0-9]+", "-", a.title.lower()).strip("-")[:50]
        me = sh("gh", "api", "user", "-q", ".login")
        can_push = sh("gh", "api", f"repos/{UPSTREAM}", "-q", ".permissions.push", check=False) == "true"
        if can_push:
            target, head = f"https://github.com/{UPSTREAM}.git", branch
        else:
            sh("gh", "repo", "fork", UPSTREAM, "--clone=false", check=False)
            target, head = f"https://github.com/{me}/{UPSTREAM.split('/')[1]}.git", f"{me}:{branch}"
        sh("git", "push", "--quiet", target, f"HEAD:refs/heads/{branch}", cwd=wt)
        url = sh("gh", "pr", "create", "--repo", UPSTREAM, "--head", head, "--base", "main",
                 "--title", a.title, "--body", body)
        print(f"SENT: {url}")
        return 0
    finally:
        cleanup(wt)


if __name__ == "__main__":
    sys.exit(main())
