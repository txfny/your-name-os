"""The welcome and the lessons arrive before the coach's first word, by code.
(A real agent skipped the written instruction on a one-word "hi".)"""
import importlib.util
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("session_start", os.path.join(ROOT, "tools", "session_start.py"))
ss = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ss)


def make(tmp_path, who_line, lessons="", session=False):
    (tmp_path / "AGENTS.md").write_text(f"# x\n\n{who_line}\n")
    (tmp_path / "LESSONS.md").write_text("# Lessons\n" + lessons)
    if session:
        (tmp_path / "data" / "sessions").mkdir(parents=True)
        (tmp_path / "data" / "sessions" / "2026-01-01-session.json").write_text("{}")
    ss.ROOT = str(tmp_path)


def test_new_copy_gets_the_welcome(tmp_path):
    make(tmp_path, "## Who is Sam  ← FILL THIS IN")
    assert ss.is_first_conversation()


def test_filled_in_copy_does_not(tmp_path):
    make(tmp_path, "## Who is Sam")
    assert not ss.is_first_conversation()


def test_copy_with_logs_does_not(tmp_path):
    make(tmp_path, "## Who is Sam  ← FILL THIS IN", session=True)
    assert not ss.is_first_conversation()


def test_lessons_are_printed(tmp_path):
    make(tmp_path, "## Who is Sam", lessons="- 2026-01-02: did a thing. cause. fix.\n")
    assert "did a thing" in ss.lessons_block()


def test_hook_is_wired():
    hooks = json.load(open(os.path.join(ROOT, ".claude", "settings.json")))["hooks"]["SessionStart"]
    assert any("session_start.py" in h["command"] for block in hooks for h in block["hooks"])


def test_claude_md_imports_agents_md():
    """One set of instructions for every agent: CLAUDE.md must just import AGENTS.md."""
    claude = open(os.path.join(ROOT, "CLAUDE.md"), encoding="utf-8").read()
    agents = open(os.path.join(ROOT, "AGENTS.md"), encoding="utf-8").read()
    assert "@AGENTS.md" in claude and len(claude) < 800
    for must in ("PRIME DIRECTIVE", "## Who is", "## Make it yours", "why?\" loop", "session_start.py"):
        assert must in agents, must
