"""The 'why?' loop's send step. These are the promises made to someone who says yes:
only the fix leaves, only template files, nothing personal."""
import importlib.util
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("send_fix", os.path.join(ROOT, "tools", "send_fix.py"))
sf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sf)


def test_template_files_pass():
    assert sf.file_problems(["azure-functions/shared/readiness.py", "rules/readiness.yaml",
                             "tests/test_x.py", "skills/coach/SKILL.md", "README.md"]) == []


def test_personal_files_are_refused():
    for p in ("data/sessions/2026-01-01-session.json", "data/working-weights.json", "LESSONS.md",
              "CLAUDE.md", "AGENTS.md", "memory-seed/user_profile.md", "my_room/room-data.js",
              "my_room/someday.json", ".env"):
        assert sf.file_problems([p]), p


def test_privacy_scan_catches_personal_details():
    patch = "\n".join([
        "+++ b/rules/readiness.yaml",
        "+# Jordan sleeps badly before exams",
        "+# contact jordan.lee@example.com",
        "+# see /Users/jordan/notes.txt",
        "+# call 646-555-0142",
    ])
    hits = sf.privacy_problems(patch, {"Jordan"})
    assert any("personal term" in h for h in hits)
    assert any("email" in h for h in hits)
    assert any("home-folder" in h for h in hits)
    assert any("phone" in h for h in hits)


def test_privacy_scan_ignores_removed_lines_and_clean_code():
    patch = "-# Jordan was here\n+        elif sleep < 7:\n+# 7+ hours per watson_2017_sleep"
    assert sf.privacy_problems(patch, {"Jordan"}) == []


def test_template_placeholder_paths_are_fine():
    assert sf.privacy_problems("+`-Users-{{YOUR_NAME}}-your-name-os`", set()) == []


def test_name_is_read_from_their_setup():
    assert sf.names_from_setup("# Setup — for Jordan 🌿\n") == {"Jordan"}
    assert sf.names_from_setup("# Setup — for {{YOUR_NAME}} 🌿\n") == set()
    assert sf.names_from_claude_md("## Who is Jordan  ← FILL THIS IN") == {"Jordan"}
    assert sf.names_from_claude_md("## Who is {{YOUR_NAME}}  ← FILL THIS IN") == set()


def test_issue_link_fallback_carries_the_fix():
    url = sf.issue_url("Sleep: 7h counted as short", sf.pr_body("a", "b", "c", "d"), "+x")
    assert url.startswith(f"https://github.com/{sf.UPSTREAM}/issues/new?")
    assert "Root+cause" in url and "patch" in url
