"""``--self-check`` tries what a packaged build can silently lose."""

import subprocess
import sys
from pathlib import Path

import src.self_check as self_check

ROOT = Path(__file__).resolve().parent.parent


def test_every_part_is_present_here():
    lines = []
    assert self_check.run(lines.append) == 0, "\n".join(lines)
    assert len(lines) == len(self_check.CHECKS)
    assert all(line.startswith("ok") for line in lines)


def test_a_missing_part_is_named_and_fails(monkeypatch):
    def broken():
        raise FileNotFoundError("data.tpk")

    monkeypatch.setattr(self_check, "CHECKS", [("fine", lambda: None), ("Unity data", broken)])
    lines = []
    assert self_check.run(lines.append) == 1
    assert lines == ["ok    fine", "FAIL  Unity data: FileNotFoundError: data.tpk"]


def test_the_launcher_runs_it_without_the_interface():
    done = subprocess.run([sys.executable, str(ROOT / "run_cli.py"), "--self-check"],
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "FAIL" not in done.stdout and "ok    " in done.stdout
