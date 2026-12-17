"""Everyone renames the template after themselves first. The whole test suite
has to still pass after that rename, or the first thing a new user sees is red."""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARKER = "{" + "{YOUR_NAME}" + "}"


def test_suite_passes_after_renaming_to_a_real_name(tmp_path):
    copy = tmp_path / "copy"
    shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", ".pytest_cache"))
    for dirpath, _, files in os.walk(copy):
        for f in files:
            p = os.path.join(dirpath, f)
            if p.endswith((".md", ".py", ".yaml", ".json", ".js", ".html", ".sh")):
                s = open(p, encoding="utf-8").read()
                if MARKER in s:
                    open(p, "w", encoding="utf-8").write(s.replace(MARKER, "Jordan"))
    r = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider",
                        "--deselect", "tests/test_survives_rename.py"],
                       cwd=copy, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:]
