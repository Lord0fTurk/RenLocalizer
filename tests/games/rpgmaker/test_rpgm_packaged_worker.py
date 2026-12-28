"""The packaged app starts itself to read JavaScript, so both launchers answer before Qt loads."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize("launcher", ["run.py", "run_cli.py"])
def test_the_launcher_is_the_worker(launcher):
    # -X importtime names every module that was loaded.
    done = subprocess.run(
        [sys.executable, "-X", "importtime", str(ROOT / launcher), "--js-ast-worker", "--validate"],
        input=b'alert("x");', capture_output=True, timeout=60, check=True)
    assert json.loads(done.stdout)["valid"] is True
    assert b"PyQt6" not in done.stderr


@pytest.mark.parametrize("launcher", ["run.py", "run_cli.py"])
def test_the_launcher_serves_many_requests(launcher):
    request = b'validate 11\nalert("x");validate 9\nvar a = ;'
    done = subprocess.run([sys.executable, str(ROOT / launcher), "--js-ast-worker", "--serve"],
                          input=request, capture_output=True, timeout=60, check=True)
    answers, rest = [], done.stdout
    while rest:
        length, rest = rest.split(b"\n", 1)
        answers.append(json.loads(rest[:int(length)]))
        rest = rest[int(length):]
    assert [answer["valid"] for answer in answers] == [True, False]
